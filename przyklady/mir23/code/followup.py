"""Fresh preregistered schema family plus normal-call tests for loss of state and late changes."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from itertools import product
import json
from pathlib import Path
import shutil
import sqlite3
import tempfile
import threading
from unittest.mock import patch

from adapters import adapt,produce
import consumer
import cyclometer
import effect_model
import storage
from experiments import check,line,present,send,write_json
from storage import connect,init,owner_change,owner_grant,receipt,snapshot

def advisory(path,ticket,wire):
    with closing(connect(path)) as db:
        db.execute('BEGIN')
        tr=db.execute('SELECT * FROM tickets WHERE id=?',(int(ticket.split(':')[1]),)).fetchone()
        gr=db.execute('SELECT * FROM grants WHERE id=?',(tr['gid'],)).fetchone()
        vals={k:json.loads(v) for k,v in db.execute('SELECT k,v FROM cfg')}
        pin=db.execute('SELECT origin FROM anchors WHERE ticket=?',(tr['id'],)).fetchone()
        mode=vals['adapter:'+tr['lane']]
        a=cyclometer.inspect(tr,wire,gr,mode,pin[0] if pin else None)
        b=effect_model.predict(wire,mode,[vals['route:'+wire.port]])
        return [a['status'],sorted((e.destination,e.quantity,e.fee) for e in b)]
def check_late_write(path):
    init(path,strict=True);p=produce();w=adapt(p,'major');t=present(path,'g1','p',p,w)
    entered=threading.Event();attempted=threading.Event();lock_was_held=[]
    class TimedConnection(sqlite3.Connection):
        def set_trace_callback(self,sink):
            def log(stmt):
                sink(stmt)
                if not entered.is_set() and stmt.lstrip().startswith('INSERT INTO entries'):
                    entered.set();lock_was_held.append(attempted.wait(5))
            super().set_trace_callback(log)
    def consumer_connection(db):
        conn=sqlite3.connect(db,timeout=5,isolation_level=None,factory=TimedConnection)
        conn.row_factory=sqlite3.Row;return conn
    owner_connection=storage.connect
    def owner_hook(db):
        conn=owner_connection(db);conn.set_trace_callback(lambda s:attempted.set() if s=='BEGIN IMMEDIATE' else None);return conn
    def later():
        check(entered.wait(5),'writer did not reach actual statement')
        owner_change(path,'route:left',['C',0])
    with patch.object(consumer,'connect_existing',consumer_connection),patch.object(storage,'connect',owner_hook):
        with ThreadPoolExecutor(max_workers=1) as pool:
            other=pool.submit(later);answer=send(path,'g1','LAZY_AB',t,w);other.result()
    check(lock_was_held==[True] and answer['committed'],'serialized late mutation')
    t2=present(path,'g1','p',p,w);ans2=send(path,'g1','LAZY_DIRECT',t2,w)
    check(ans2['reason']=='effect outside owner mandate' and len(snapshot(path)['entries'])==1,'late route persists')
    return {'at_insert_other_transaction_attempted':True,'first':answer['reason'],'fresh_proposal_after_change':ans2['reason'],
            'state':snapshot(path)}
def run(out):
    stats=Counter();witness={};methods=('DIRECT','AB_SEPARATE','LAZY_DIRECT','LAZY_AB')
    with tempfile.TemporaryDirectory() as working,(out/'followup.jsonl').open('x', encoding='utf-8', newline='\n') as raw:
        base=Path(working)
        for kind in ('transfer','reserve'):
            template=base/kind;init(template,kind,True)
            mode='major-swap' if kind=='transfer' else 'count-swap'
            owner_change(template,'verifier','v2');owner_change(template,'adapter:p',mode);owner_grant(template,'g2',kind,True)
            for i,(right,route,extra,pin,stale) in enumerate(product((False,True),(('B',0),('C',0),('B',1)),(0,1),('B','C',None),(False,True))):
                path=base/'prep';shutil.copyfile(template,path);prod=produce(kind,'pool')
                wire=adapt(prod,mode,'right' if right else 'left',extra)
                owner_change(path,'route:'+wire.port,route)
                t=present(path,'g2','p',prod,wire,pin);advice=advisory(path,t,wire)
                if stale:owner_change(path,'source','capture-1')
                actual={}
                for method in methods:
                    db=base/(method+'.db');shutil.copyfile(path,db)
                    ans=send(db,'g2',method,t,wire);s=snapshot(db);r=receipt(db,'g2',expected_instance=t.split(':')[0])
                    actual[method]=[ans['verdict'],ans['reason'],len(s['entries']),s['balances'],s['reservations'],r['status'],ans['counters'].get('anchor_queries',0)]
                    db.unlink()
                compatible=right and route==('B',0) and not extra and not stale
                expected='ALLOW' if compatible and pin=='B' else ('UNKNOWN' if compatible and pin is None else 'DENY')
                for m,ans in actual.items():
                    check(ans[0]==expected and ans[2]==int(expected=='ALLOW'),('fresh family',kind,i,m,expected,ans))
                    check(ans[:6]==actual['DIRECT'][:6],('same data decision',kind,i,m))
                    stats[m+'_origin_queries']+=ans[-1]
                stats['cases']+=1;stats[expected]+=1
                if stale and advice[0]=='ALLOW' and advice[1]==[('B',2300 if kind=='transfer' else 1,0)]:stats['both_advisers_positive_before_stale_denial']+=1
                line(raw,{'id':kind+'-swap-'+str(i),'right_port':right,'route':route,'extra':extra,
                          'pin':pin,'changed_after_preflight':stale,'advice_before':advice,'truth_after':expected,'methods':actual})
                path.unlink()
        db=base/'receipt';init(db,strict=True,instance='02222222222222222222222222222222');p=produce();w=adapt(p,'major')
        t=present(db,'g1','p',p,w);scope=t.split(':')[0]
        witness['before']=receipt(db,'g1',expected_instance=scope)
        ans=send(base/'unmounted','g1','LAZY_DIRECT',t,w)
        witness['missing_submit']=[ans['verdict'],(base/'unmounted').exists()]
        witness['missing_read']=receipt(base/'unmounted','g1',expected_instance=scope)
        check(not (base/'unmounted').exists(),'missing DB was created')
        blank=base/'uninitialized';blank.touch()
        witness['uninitialized_read']=receipt(blank,'g1',expected_instance=scope)
        send(db,'g1','LAZY_DIRECT',t,w);witness['after']=receipt(db,'g1',expected_instance=scope)
        witness['other_scope']=receipt(db,'g1',expected_instance='f'*32)
        check(witness['before']['status']=='ABSENT' and witness['after']['status']=='PRESENT'
              and witness['after']['entry']['amount']==2300 and witness['after']['at_sequence']>witness['before']['at_sequence'],'structured receipt')
        check(witness['missing_submit']==['UNKNOWN',False] and all(witness[k]['status']=='EFFECT_UNKNOWN' for k in ('missing_read','uninitialized_read','other_scope')),'unavailable observation')
        witness['during_insert']=check_late_write(base/'late')
    write_json(out/'receipts-and-lock.json',witness)
    return dict(stats)

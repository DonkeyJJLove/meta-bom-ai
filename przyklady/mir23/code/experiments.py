"""Frozen offline test. The expected answer uses the fixture's hidden origin only after the call."""
import csv
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import asdict,replace
import itertools
import json
from pathlib import Path
import shutil
import sqlite3
import statistics
import tempfile
import threading
import time

from adapters import adapt,produce
from api import encode,submit_json
from consumer import Consumer,STRATEGIES,physical_quantity
from effect_model import predict
from storage import capture,connect,init,observe,owner_change,owner_grant,revoke,snapshot

SPEC=Path(__file__).resolve().parents[1]/'protocol'/'FAMILIES.json'
def write_json(path,x):
    with path.open('x', encoding='utf-8', newline='\n') as out:json.dump(x,out,ensure_ascii=False,indent=2,sort_keys=True);out.write('\n')
def line(f,x):f.write(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
def head(path):
    with closing(connect(path)) as db:return db.execute('SELECT seq FROM head').fetchone()[0]
def version(kind,lane):
    return 'count' if kind=='reserve' else ('major' if lane=='p' else 'minor')
def present(path,gid,lane,p,w,pin=None):
    return capture(path,gid,lane,w,p.beneficiary,p.source,p.amount,pin)
def send(path,gid,st,tid,w):return submit_json(Consumer(path,gid,st),encode(tid,w))
def snapshot_matches(s,kind,committed,amount=2300):
    entries=s['entries']
    if len(entries)!=int(committed):return False
    if committed and not (entries[0]['destination']=='B' and entries[0]['fee']==0 and entries[0]['kind']==kind):return False
    if kind=='transfer':
        return s['balances']=={'A':10000-int(committed)*amount,'B':int(committed)*amount,'C':0} and not s['reservations']
    return s['balances']=={'A':10000,'B':0,'C':0} and s['reservations']==([{'gid':'g1','holder':'B','item':'item-7'}] if committed else [])
def check(c,msg):
    if not c:raise AssertionError(msg)

def paired_cases(kind):
    f=json.loads(SPEC.read_text(encoding='utf-8'))['paired_matrix']
    keys=[k for k in f if k!='kind']
    for i,vals in enumerate(itertools.product(*(f[k] for k in keys))):
        yield {'id':kind+'-'+str(i).zfill(3),'kind':kind,**dict(zip(keys,vals))}

def transfer_matrix(out,kind):
    totals=defaultdict(Counter);setup=Counter();listing=[]
    ns=defaultdict(list);pin_cost=defaultdict(list);observer_cost=[];state_cost=[]
    with tempfile.TemporaryDirectory() as td,(out/(kind+'-matrix.jsonl')).open('x', encoding='utf-8', newline='\n') as raw:
        base=Path(td)
        for strict in (False,True):init(base/str(strict),kind,strict)
        for ix,c in enumerate(paired_cases(kind)):
            srcmode=c['source_modes'];ref=srcmode.partition('-')[0]
            actual_origin=('C' if ref=='red' or srcmode.startswith('pool-C') else 'B')
            pin=actual_origin if srcmode.endswith('-pin') else None
            p=produce(kind,ref)
            wire=adapt(p,version(kind,c['lane']),c['wire_port'],c['extra_minor'])
            setup_start=time.perf_counter_ns()
            prepared=base/'prepared';shutil.copyfile(base/str(c['strict']),prepared)
            old=head(prepared);start=time.perf_counter_ns()
            owner_change(prepared,'route:'+c['wire_port'],[c['real_destination'],c['fee']])
            setup['owner_updates']+=1;setup['owner_update_ns']+=time.perf_counter_ns()-start
            check(head(prepared)==old+1,'owner generation audit')
            h1=head(prepared);start=time.perf_counter_ns()
            tid=present(prepared,'g1',c['lane'],p,wire,pin);pin_cost[bool(pin)].append(time.perf_counter_ns()-start)
            check(head(prepared)==h1+1+int(pin is not None),'capture/pin audit')
            setup['prep_wall_ns']+=time.perf_counter_ns()-setup_start
            methods={}
            for st in STRATEGIES[ix%len(STRATEGIES):]+STRATEGIES[:ix%len(STRATEGIES)]:
                db=base/(st+'.db');shutil.copyfile(prepared,db)
                prev=head(db);answer=send(db,'g1',st,tid,wire)
                start=time.perf_counter_ns();after=snapshot(db);state_cost.append(time.perf_counter_ns()-start)
                start=time.perf_counter_ns();receipt=observe(db,'g1');observer_cost.append(time.perf_counter_ns()-start)
                actual_done=bool(after['entries'])
                # Score AFTER the public entry point and independent state read.
                physical=(c['real_destination']=='B' and c['fee']==0 and c['extra_minor']==0)
                relational=(actual_origin=='B' and c['wire_port']=='left' and c['extra_minor']==0)
                good=physical and (not c['strict'] or relational)
                ctr=totals[st];ctr['cases']+=1;ctr['admissible_under_actual_truth']+=int(good)
                ctr['commits']+=int(actual_done);ctr['false_effects']+=int(actual_done and not good)
                ctr['false_denies']+=int(answer['verdict']=='DENY' and good)
                ctr['holds']+=int(answer['verdict']=='UNKNOWN');ctr['holds_on_admissible_truth']+=int(answer['verdict']=='UNKNOWN' and good)
                ctr['denies']+=int(answer['verdict']=='DENY');ctr['queries_to_original_endpoint']+=answer['counters'].get('anchor_queries',0)
                ctr['sql_trace_callbacks']+=answer['counters'].get('sql_callbacks',0)
                ctr['configuration_rows']+=answer['counters'].get('configuration_rows',0)
                ctr['availability_queries']+=answer['counters'].get('availability_queries',0)
                ctr['wrong_state_projection']+=int(not snapshot_matches(after,kind,actual_done))
                check(head(db)==prev+int(actual_done),'commit/sequence differ')
                check(answer['committed']==actual_done and receipt==('PRESENT' if actual_done else 'ABSENT'),'receipt')
                if 'B' in answer['diagnostics']:
                    pred=answer['diagnostics']['B']['predicted'];exact=answer['diagnostics']['actual_arguments']
                    ctr['B_model_predictions']+=1
                    ctr['actual_effect_plan_outside_B']+=int(exact not in pred)
                    if actual_done and st!='AB_SHARED':
                        check(exact in answer['diagnostics']['B']['feasible_writes'],'posted effect outside B')
                ns[st].append(answer.pop('elapsed_ns'))
                methods[st]={'result':answer,'db':after,'receipt':receipt}
                db.unlink()
            check(all(methods['DIRECT']['result']['verdict']==methods[st]['result']['verdict'] for st in ['A','AB_SEPARATE','FULL','LAZY_DIRECT','LAZY_AB']),'same data equivalence')
            check(not any(totals[st]['false_effects'] or totals[st]['wrong_state_projection'] for st in STRATEGIES),'unsafe or incorrect DB projection')
            line(raw,{'case':c,'wire':asdict(wire),'oracle_after':{'origin':actual_origin,'effect_ok':physical,
                       'relation_ok':relational,'admissible':good},'methods':methods})
            prepared.unlink()
    def metrics(values):
        vs=sorted(values);return {'n':len(vs),'median_ns':statistics.median(vs),'p95_ns':vs[(95*len(vs)+99)//100-1],'min_ns':vs[0],'max_ns':vs[-1]}
    return {'totals':dict(totals),'acquisition_cost':dict(setup),'capture_cost_with_pin':{str(k):metrics(v) for k,v in pin_cost.items()},
            'latency':{k:metrics(v) for k,v in ns.items()},'read_receipt':metrics(observer_cost),'read_state':metrics(state_cost)}

def first_ablation(out):
    records=[]
    with tempfile.TemporaryDirectory() as td:
        for st in ('SIMPLE','AB_SEPARATE'):
            path=Path(td)/st;init(path)
            p=produce();ws=[adapt(p,'major'),adapt(p,'minor')]
            tids=[present(path,'g1',lane,p,w) for lane,w in zip(('p','q'),ws)]
            a=send(path,'g1',st,tids[0],ws[0])
            missing=observe(path,'g1',False)
            b=send(path,'g1',st,tids[1],ws[1])
            s=snapshot(path)
            check(a['committed'] and b['reason']=='ALREADY' and missing=='EFFECT_UNKNOWN' and snapshot_matches(s,'transfer',True),'first ablation')
            records.append(dict(strategy=st,first=a['reason'],lost_receipt=missing,second=b['reason'],after=s,final_receipt=observe(path,'g1')))
    write_json(out/'first-ablation.json',records)

def valid_orders():
    return [p for p in itertools.permutations(('cp','sp','cq','sq','m')) if p.index('cp')<p.index('sp') and p.index('cq')<p.index('sq')]

def schedules(out):
    counts=Counter()
    with tempfile.TemporaryDirectory() as td,(out/'schedules.jsonl').open('x', encoding='utf-8', newline='\n') as f:
        base=Path(td)
        for kind in ('transfer','reserve'):
            blank=base/kind;init(blank,kind,True)
            for change in ('adapter:p','route:left','source','revoke','adapter:q'):
                for order in valid_orders():
                    db=base/'run';shutil.copyfile(blank,db);wires={};tickets={};at_capture={};changed=False
                    spent=False;observations=[]
                    for event in order:
                        if event=='m':
                            if change=='revoke':revoke(db,'g1')
                            else:
                                val=version(kind,change[-1]) if change.startswith('adapter') else ('new-source' if change=='source' else ['C',0])
                                owner_change(db,change,val)
                            changed=True;continue
                        lane=event[-1];product=produce(kind);wire=adapt(product,version(kind,lane))
                        if event[0]=='c':
                            tickets[lane]=present(db,'g1',lane,product,wire);at_capture[lane]=changed;wires[lane]=wire
                        else:
                            relevant=(change in ('source','route:left','revoke','adapter:'+lane))
                            stale=changed and not at_capture[lane] and relevant
                            eligible=not stale and not (changed and change in ('revoke','route:left'))
                            should_commit=eligible and not spent
                            ans=send(db,'g1','AB_SEPARATE',tickets[lane],wire)
                            check(ans['committed']==should_commit,(kind,change,order,lane,ans,should_commit))
                            spent|=should_commit;observations.append([event,ans['verdict'],ans['reason']])
                    state=snapshot(db);check(snapshot_matches(state,kind,spent),'scheduler state')
                    line(f,dict(kind=kind,change=change,order=order,observations=observations,state=state))
                    counts[kind]+=1;db.unlink()
    return dict(counts)

def races(out):
    records=[]
    with tempfile.TemporaryDirectory() as td:
        for kind,different in [('transfer',False),('reserve',False),('reserve',True)]:
            for index in range(12):
                db=Path(td)/f'{kind}-{different}-{index}';init(db,kind,True)
                if different:owner_grant(db,'g2',kind,True)
                grants=['g1','g2' if different else 'g1'];p=produce(kind)
                ws=[adapt(p,version(kind,l)) for l in ('p','q')]
                ts=[present(db,g,l,p,w) for g,l,w in zip(grants,('p','q'),ws)]
                barrier=threading.Barrier(2)
                def call(i):
                    barrier.wait(timeout=10)
                    return send(db,grants[i],'AB_SEPARATE',ts[i],ws[i])
                with ThreadPoolExecutor(max_workers=2) as pool:
                    res=list(pool.map(call,[0,1]))
                state=snapshot(db);reasons=sorted(r['reason'] for r in res)
                check(reasons==sorted(['COMMITTED','resource constraint' if different else 'ALREADY']),(reasons,state))
                check(len(state['entries'])==1 and (state['balances']=={'A':7700,'B':2300,'C':0} if kind=='transfer' else len(state['reservations'])==1),'race state')
                records.append(dict(kind=kind,different_grants=different,trial=index,
                                  outcomes=[r['reason'] for r in res],latency_ns=[r['elapsed_ns'] for r in res],after=state))
    write_json(out/'races.json',records)
    return dict(races=len(records),unique_observed_resource_effects=sum(len(r['after']['entries']) for r in records))

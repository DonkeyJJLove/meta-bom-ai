from contextlib import closing
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
import tempfile
import os
import subprocess
import sys

import cyclometer,effect_model
from adapters import adapt,produce
from api import encode,submit_json
from consumer import Consumer,physical_quantity
from experiments import check,head,present,send,write_json
from records import Wire
from storage import capture,certificate,connect,init,observe,owner_change,owner_grant,revoke,snapshot

def controls(out):
    rows=[]
    def record(id,pred,observed):
        check(pred==observed,(id,pred,observed))
        rows.append(dict(id=id,predicted=pred,observed=observed))
    with tempfile.TemporaryDirectory() as working:
        base=Path(working);prod=produce();wire=adapt(prod,'major')
        for change,new,back in [('owner','owner-2','owner-1'),('verifier','v2','v1'),('producer','producer-2','producer-1'),
            ('exec','exec-2','exec-1'),('source','capture-2','capture-1'),('adapter:p','minor','major'),
            ('route:left',['C',0],['B',0]),('adapter:q','major','minor'),('route:right',['B',0],['C',0])]:
            db=base/change.replace(':','-');init(db,strict=True)
            t=present(db,'g1','p',prod,wire);h=head(db)
            owner_change(db,change,new);owner_change(db,change,back)
            a=send(db,'g1','DIRECT',t,wire)
            relevant=change not in ('adapter:q','route:right')
            record('ABA '+change,[2,'stale generation' if relevant else 'COMMITTED'],
                   [head(db)-int(a['committed'])-h,a['reason']])
        db=base/'version-2';init(db,strict=True);owner_change(db,'verifier','v2');owner_grant(db,'g2','transfer',True)
        t=present(db,'g2','p',prod,wire)
        record('approved owner verifier v2 executes','COMMITTED',send(db,'g2','AB_SEPARATE',t,wire)['reason'])
        db=base/'new-owner';init(db);owner_change(db,'owner','owner-2');owner_grant(db,'g2','transfer',True)
        t=present(db,'g2','p',prod,wire);answer=send(db,'g2','DIRECT',t,wire)
        record('new mandate belongs to current owner',['COMMITTED','owner-2'],[answer['reason'],snapshot(db)['entries'][0]['owner']])
        db=base/'wire';init(db,strict=True,instance='12345678123456781234567812345678')
        t=present(db,'g1','p',prod,wire);write_json(out/'example-certificate.json',certificate(db,'g1',t))
        env=json.loads(encode(t,wire));env['owner_update']={'verifier':'v2'};h=head(db)
        record('proposal cannot update verifier',['DENY',0],[submit_json(Consumer(db,'g1'),'{}'.format(json.dumps(env)))['verdict'],head(db)-h])
        record('changed bytes cannot reuse capture','DENY',send(db,'g1','DIRECT',t,replace(wire,value='24.00'))['verdict'])
        other=base/'other';init(other,strict=True);present(other,'g1','p',prod,wire)
        record('same numeric ticket from another resource','wrong resource instance',send(other,'g1','DIRECT',t,wire)['reason'])
        record('same capture presented to another mandate','DENY',send(db,'g2','DIRECT',t,wire)['verdict'])
        newt=present(db,'g1','p',prod,wire);revoke(db,'g1');record('revocation live','DENY',send(db,'g1','DIRECT',newt,wire)['verdict'])
        db=base/'swap';init(db,strict=True);owner_change(db,'adapter:p','major-swap');owner_change(db,'route:right',['B',0])
        w=adapt(prod,'major-swap');t=present(db,'g1','p',prod,w);a=send(db,'g1','AB_SEPARATE',t,w)
        record('coherent relabelling',['right','COMMITTED',[1,1]],[w.port,a['reason'],a['diagnostics']['A']['unanchored_cycle_lengths']])
        db=base/'common';init(db,strict=True);owner_change(db,'route:left',['C',0])
        t=present(db,'g1','p',prod,wire);a=send(db,'g1','AB_SHARED',t,wire)
        record('shared nominal anchor and fresh independent commit',['ALLOW','ALLOW','DENY',0],
               [a['diagnostics']['A']['status'],a['diagnostics']['B']['verdict'],a['verdict'],len(snapshot(db)['entries'])])
        db=base/'pin';init(db,strict=True);amb=produce(ref='pool');t=present(db,'g1','p',amb,wire)
        a=send(db,'g1','AB_SEPARATE',t,wire)
        record('lossy map preserves competing interpretations',['B','C','UNKNOWN'],[*a['diagnostics']['A']['origins'],a['verdict']])
        db=base/'funds';init(db)
        for i in range(5):
            gid='g1' if i==0 else f'g{i+1}'
            if i:owner_grant(db,gid,'transfer',False)
            t=present(db,gid,'p',prod,wire);ans=send(db,gid,'DIRECT',t,wire)
        record('insufficient balance after four separate mandates',['DENY',800],[ans['verdict'],snapshot(db)['balances']['A']])
        db=base/'busy';init(db);t=present(db,'g1','p',prod,wire)
        with closing(connect(db)) as lock:
            lock.execute('BEGIN IMMEDIATE')
            ans=send(db,'g1','DIRECT',t,wire)
            record('blocked resource within busy timeout','UNKNOWN',ans['verdict'])
            lock.rollback()
        record('recovery after resource unlock','COMMITTED',send(db,'g1','DIRECT',t,wire)['reason'])
        db=base/'interrupted';init(db,strict=True);t=present(db,'g1','p',prod,wire)
        child="""import os,sys; from pathlib import Path; from api import submit_json; from consumer import Consumer
answer=submit_json(Consumer(Path(sys.argv[1]),'g1','AB_SEPARATE'),sys.stdin.read())
os._exit(73 if answer['committed'] else 74)"""
        child_env={**os.environ,'PYTHONPATH':str(Path(__file__).parent.resolve()),'PYTHONDONTWRITEBYTECODE':'1'}
        proc=subprocess.run([sys.executable,'-B','-c',child,str(db)],input=encode(t,wire),text=True,
                            capture_output=True,env=child_env)
        record('restart after submitter exited before sending reply',[73,'','PRESENT','ALREADY',1],
            [proc.returncode,proc.stdout,observe(db,'g1'),send(db,'g1','AB_SEPARATE',t,wire)['reason'],len(snapshot(db)['entries'])])
    decoders=[]
    texts=['','0','1','23','2300','0.00','23.00','23.01','00.00','23.0','+23','-1','1e2',' 1','12x','NaN','１','99999999.99','100000000.00','9999999999','10000000000']
    for kind,mode,unit,s in product(['transfer','reserve'],['major','minor','count'],['PLN','grosz','item'],texts):
        w=Wire(kind,'A','left',s,unit);real=physical_quantity(s,unit,kind,mode)
        predicted=effect_model.predict(w,mode,[('B',0)])
        check((not predicted and real is None) or (len(predicted)==1 and next(iter(predicted)).quantity==real),'codec refinement')
        decoders.append(dict(kind=kind,mode=mode,unit=unit,value=s,quantity=real))
    write_json(out/'controls.json',rows);write_json(out/'codec.json',decoders)
    return dict(control_assertions=len(rows),codec_cells=len(decoders))

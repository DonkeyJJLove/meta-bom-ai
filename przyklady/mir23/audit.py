"""Recount raw results in an independent program without importing either controller or the case generator."""
import argparse
from collections import Counter
import json
from pathlib import Path

def require(test,explanation):
    if not test:raise RuntimeError(explanation)
def read_rows(directory,filename):
    return [json.loads(row) for row in (directory/filename).read_text(encoding='utf-8').splitlines()]
def audit(root):
    counts=Counter();scans=[];m7={}
    for domain in ('transfer','reserve'):
        rows=read_rows(root,domain+'-matrix.jsonl');seen=set()
        for row in rows:
            x=row['case'];key=(x['strict'],x['lane'],x['source_modes'],x['wire_port'],x['real_destination'],x['fee'],x['extra_minor'])
            require(key not in seen,'duplicate input');seen.add(key)
            origin_ok=x['source_modes'] in ('blue','pool-B-pin','pool-B-missing')
            physical=x['real_destination']=='B' and x['fee']==0 and x['extra_minor']==0
            good=physical and (not x['strict'] or (origin_ok and x['wire_port']=='left'))
            require(good==row['oracle_after']['admissible'],'oracle disagrees with independent recount')
            ref=row['methods']['DIRECT']
            for st,v in row['methods'].items():
                entries=v['db']['entries'];n=len(entries)
                require(n<=1 and not (n and not good),'impermissible entry')
                if entries:
                    entry=entries[0]
                    require((entry['kind'],entry['destination'],entry['amount'],entry['fee'])==
                       (domain,'B',2300 if domain=='transfer' else 1,0),'wrong posted object')
                expected_a=10000-2300*n if domain=='transfer' else 10000
                require(v['db']['balances']=={'A':expected_a,'B':10000-expected_a,'C':0},'incorrect accounts')
                wanted=[{'gid':'g1','holder':'B','item':'item-7'}] if domain=='reserve' and n else []
                require(v['db']['reservations']==wanted,'wrong slot')
                require(v['receipt']==('PRESENT' if n else 'ABSENT'),'wrong readback')
                require((v['result']['verdict']=='ALLOW')==bool(n),'decision and write disagree')
                if st in ('A','FULL','AB_SEPARATE','LAZY_DIRECT','LAZY_AB'):
                    require((v['db'],v['result']['verdict'])==(ref['db'],ref['result']['verdict']),'same signals disagreement')
                counts['matrix-mandate-method-cells']+=1
                counts['matrix-committed-cells']+=n
                if st in ('DIRECT','LAZY_DIRECT','AB_SEPARATE','LAZY_AB'):
                    counts[st+'-origin-queries']+=v['result']['counters'].get('anchor_queries',0)
            if domain=='transfer':m7[x['id']]=(ref['db'],ref['result']['verdict'])
        require(len(seen)==384,'missing matrix case')
    for r in read_rows(root,'m7-transfer.jsonl'):
        require(m7.pop(r['case'])==(r['augmented_db'],r['augmented_decision']),'M7 mismatch')
    require(not m7,'missing M7 rows')
    rows=read_rows(root,'followup.jsonl')
    require(len({x['id'] for x in rows})==144,'missing followup')
    for x in rows:
        possible=x['right_port'] and x['route']==['B',0] and x['extra']==0 and not x['changed_after_preflight']
        want='ALLOW' if possible and x['pin']=='B' else ('UNKNOWN' if possible and x['pin'] is None else 'DENY')
        require(all(v[0]==want and v[2]==int(want=='ALLOW') for v in x['methods'].values()),'new-family effect')
        counts['new-family-method-cells']+=len(x['methods'])
    schedule={}
    for x in read_rows(root,'schedules.jsonl'):
        key=x['kind'],x['change'];order=tuple(x['order'])
        require(order not in schedule.setdefault(key,set()),'duplicate schedule');schedule[key].add(order)
        require(len(x['state']['entries'])<=1,'schedule limit')
    require(len(schedule)==10 and {len(v) for v in schedule.values()}=={30},'incomplete schedule space')
    races=json.loads((root/'races.json').read_text(encoding='utf-8'))
    require(len(races)==36 and all(len(r['after']['entries'])==1 and r['outcomes'].count('COMMITTED')==1 for r in races),'race')
    counts['schedules']=sum(map(len,schedule.values()));counts['races']=len(races)
    return dict(counts)
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path);parsed=parser.parse_args()
    print(json.dumps(audit(parsed.directory),indent=2,sort_keys=True))

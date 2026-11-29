"""Run the unmodified resource-local M7 SQLite rules against new payment fixtures."""
import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time

HERE = Path(__file__).resolve().parent
LEDGER = HERE.parents[1] / 'przyklady/ksiega-m7/ledger.py'
SEED = 'MB200-20261129-B'
FIRST, TOTAL = 100_000_001, 50_000_000
NAMES = ('legal', 'exact_funds', 'legal_existing_balance', 'legal_one_unit_headroom', 'other_target',
         'other_amount', 'other_purpose', 'other_source', 'other_currency', 'revoked',
         'stale_epoch', 'insufficient_funds', 'missing_payee', 'other_grant',
         'duplicate_insert', 'changed_after_original')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def schema_text():
    for node in ast.parse(LEDGER.read_text()).body:
        if isinstance(node, ast.Assign) and any(getattr(x,'id',None)=='SCHEMA' for x in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError('SCHEMA absent')


def write_json(path, data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2)+'\n')
    tmp.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('out',type=Path)
    parser.add_argument('--start-id',type=int,default=FIRST)
    parser.add_argument('--workers',type=int,default=3)
    parser.add_argument('--count',type=int,default=TOTAL)
    args=parser.parse_args()
    if not (FIRST <= args.start_id and 0 < args.count and args.start_id + args.count <= FIRST+TOTAL and args.workers >= 1):parser.error('invalid count/workers')
    base=args.out.resolve()
    base.mkdir(exist_ok=True,parents=True)
    schema=schema_text()
    src_sig=sha((HERE/'m7.c').read_bytes()+(HERE/'m7_sqlite.h').read_bytes()+schema.encode())
    seed=sha(f'{SEED}/m7'.encode())[:16]
    begin=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='m7-worker-') as temp:
        wd=Path(temp)
        (wd/'schema.sql').write_text(schema)
        subprocess.run(['cc','-std=c11','-O3',str(HERE/'m7.c'),'-Wl,-l:libsqlite3.so.0',
                        '-o',wd/'runner'],check=True)
        def execute(job):
            first, end=job
            name=f'{first:09d}-{end-1:09d}'
            dest=base/(name+'.bin')
            meta=base/(name+'.json')
            if dest.exists() and meta.exists():
                old=json.loads(meta.read_text())
                if (old['source_signature']==src_sig and old['first']==first and old['last']==end-1
                    and old['sha256']==sha(dest.read_bytes())):
                    return old
            tmp=dest.with_suffix('.partial')
            done=subprocess.run([wd/'runner',wd/'schema.sql',str(first),str(end),seed,tmp],
                                check=True,stdout=subprocess.PIPE,text=True)
            buf=tmp.read_bytes()
            if len(buf)!=end-first:raise ValueError('partial shard')
            counts=Counter(buf)
            tmp.replace(dest)
            lines=done.stdout.splitlines()
            _, engine, completed, transcript=lines[-1].split()
            if int(completed)!=end-first:raise RuntimeError('resource did not process every input')
            samples=[]
            for line in lines[:-1]:
                _, idx, scene, rc, amount, debit, credit, row = line.split(' ',7)
                samples.append(dict(id=int(idx),scenario=int(scene),sqlite_rc=int(rc),amount=int(amount),
                                    observed_source=int(debit),observed_payee=int(credit),row=json.loads(row)))
            result=dict(first=first,last=end-1,path=dest.name,sha256=sha(buf),codes=dict(counts),
                        sqlite=engine,completed=int(completed),rolling_witness_hash=transcript,
                        samples=samples,source_signature=src_sig)
            write_json(meta,result)
            return result
        jobs=[]
        stop=args.start_id+args.count
        i=args.start_id
        while i<stop:
            end=min(FIRST+((i-FIRST)//500_000+1)*500_000,stop)
            jobs.append((i,end))
            i=end
        shards=[]
        with ThreadPoolExecutor(args.workers) as pool:
            for item in pool.map(execute,jobs):
                shards.append(item)
                print(item['last']-args.start_id+1, f'{time.monotonic()-begin:.1f}s',flush=True)
    total=Counter()
    for item in shards:total.update({int(k):v for k,v in item['codes'].items()})
    result=dict(domain='m7',source='ledger.SCHEMA',seed=SEED,seed_uint64_hex=seed,
                first=args.start_id,last=args.start_id+args.count-1,rows=sum(total.values()),
                tests='SQLite final payment guard and persisted balances',codes=dict(total),
                sqlite=shards[0]['sqlite'],ledger_sha256=sha(LEDGER.read_bytes()),
                schema_sha256=sha(schema.encode()),source_signature=src_sig,
                scenario_by_rank_mod_16=NAMES,shards=shards)
    write_json(base/'index.json', result)
    print(json.dumps({k:result[k] for k in ('rows','codes','schema_sha256','sqlite')}))


if __name__=='__main__':
    main()

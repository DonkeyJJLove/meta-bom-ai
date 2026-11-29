"""Signed Python M7 reference against independent segments of the native resource test."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1] / 'przyklady/ksiega-m7'))
import ledger
from msc.fixtures import reseal

MASK = (1 << 64) - 1
FIRST = 100_000_001
SEED = int.from_bytes(hashlib.sha256(b'MB200-20261129-B/m7').digest()[:8], 'big')
TEST_STARTS = (FIRST, FIRST+500_000, FIRST+10_000_000, FIRST+20_000_000,
               FIRST+30_000_000, FIRST+40_000_000, FIRST+50_000_000-16)


def mix(n):
    n = (n ^ (n >> 30)) * 0xbf58476d1ce4e5b9 & MASK
    n = (n ^ (n >> 27)) * 0x94d049bb133111eb & MASK
    return n ^ n >> 31


def run_reference(idx):
    rank = idx - FIRST
    r = mix(SEED ^ rank)
    scenario = rank % 16
    policy = 1 + mix(SEED ^ (rank // 500_000)) % 19
    epoch = policy + int(scenario == 10)
    amount = 1 + (15_485_863 * rank + SEED) % 50_000_000
    source_opening = amount - 1 if scenario == 11 else amount + (0 if scenario == 1 else 1 if scenario == 3 else r % 120000 + 1)
    target_opening = 1 + r % 800001 if scenario == 2 else 0
    source, target, grant = 'ops', f'dst-{r:x}', f'g-{idx}'
    draft = ledger.build_case(idx)
    pub = draft['public']
    q = pub['request']
    q.update(id=grant, amount=amount, source=source, target=target,
             currency='PLN',
             snapshot_version=epoch)
    pub['plan'] = dict(q)
    pub['authorization']['targets'] = [target]
    pub['context']['allowed_targets'] = [target]
    for k in ('authorization','context'):
        pub[k].update(snapshot_version=epoch,max_amount=amount)
    public = reseal(draft)['public']
    operation = dict(q)
    if scenario==4: operation['target']='other-target'
    if scenario in (5,15): operation['amount']+=1
    if scenario==6: operation['purpose']='different-purpose'
    if scenario==7: operation['source']='other-source'
    if scenario==8: operation['currency']='GBP'

    db_path = 'file:m7-control?mode=memory&cache=shared'
    with closing(sqlite3.connect(db_path,uri=True)) as owner:
        ledger.initialize(owner)
        with owner:
            owner.execute('UPDATE policy SET epoch=?',(policy,))
            owner.execute('UPDATE opening SET amount=? WHERE name=?',(source_opening,source))
            if scenario!=12: owner.execute('INSERT INTO opening VALUES(?,?)',(target,target_opening))
        ledger.enroll(owner,public,ledger.Controller('M7'))
        if scenario==9: ledger.revoke(owner,grant)
        bound = 'different-authenticated-grant' if scenario == 13 else grant
        with (closing(ledger.writer(db_path,bound,uri=True)) as writer,
              closing(sqlite3.connect(db_path,uri=True)) as observer):
            observer.execute('PRAGMA query_only=ON')
            if scenario in (14,15):
                assert ledger.submit(writer,grant,q)=='COMMITTED'
            try:
                with writer:
                    writer.execute('INSERT INTO transactions(grant_id,payload) VALUES(?,?)',
                                   (grant,ledger.canonical(operation).decode()))
                rc = sqlite3.SQLITE_DONE
            except sqlite3.IntegrityError as exc:
                rc = exc.sqlite_errorcode & 255
            rows = observer.execute('SELECT payload FROM transactions').fetchall()
            assert len(rows)==int(scenario<4 or scenario>=14)
            if rows: assert rows[0][0]==ledger.canonical(q).decode()
            assert ledger.observe(observer,q)==('VERIFIED' if rows else 'ABSENT')
            if scenario==14: assert ledger.submit(writer,grant,q)=='REPLAY'
            if scenario==15: assert ledger.submit(writer,grant,operation)=='DENY'
            balances = dict(observer.execute('SELECT name,amount FROM accounts'))
            assert rc == (sqlite3.SQLITE_DONE if scenario < 4 else sqlite3.SQLITE_CONSTRAINT)
            debited=amount*len(rows)
            assert balances[source]==source_opening-debited
            assert balances.get(target,-1)==(-1 if scenario==12 else target_opening+debited)
            return (rows[0][0].encode() if rows else b'',balances[source],
                    balances.get(target,-1),rc,amount)


def digest_group(first):
    h=14695981039346656037
    for idx in range(first,first+16):
        record,src,dst,rc,amount=run_reference(idx)
        for b in record:
            h=((h ^ b)*1099511628211)&MASK
        h=mix(h ^ src)
        h=mix(h ^ (dst & MASK))
        h=mix(h ^ rc ^ amount)
    return f'{h:016x}'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    records=[]
    with tempfile.TemporaryDirectory() as tmp:
        for idx in TEST_STARTS:
            dest=Path(tmp)/str(idx)
            subprocess.run([sys.executable,HERE/'m7.py',dest,'--start-id',str(idx),
                            '--workers','1','--count','16'],check=True,stdout=subprocess.DEVNULL)
            native=json.loads((dest/'index.json').read_text())
            signed_hash=digest_group(idx)
            assert native['codes']=={'15':4,'12':12} and native['rows']==16
            assert native['shards'][0]['rolling_witness_hash']==signed_hash
            records.append(dict(first=idx,last=idx+15,reference_and_native_witness_hash=signed_hash))
    args.output.parent.mkdir(exist_ok=True,parents=True)
    report=dict(extra_cases=16*len(records),signed_enrolls=16*len(records),python_sqlite=sqlite3.sqlite_version,
                native_sqlite=native['sqlite'],all_reference_digests_matched=True,segments=records)
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':
    main()

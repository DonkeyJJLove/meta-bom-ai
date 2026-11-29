"""Verify per-ID outcome bytes and reconstruct the resource evidence of every M7 shard."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
FIRST, TOTAL = 100_000_001, 50_000_000


def verify(path, native):
    proof=json.loads(path.read_text())
    file=path.parent / proof['path']
    first, last=proof['first'], proof['last']
    data=file.read_bytes()
    if proof['completed'] != len(data) or len(data)!=last-first+1:
        raise ValueError(f'{file}: wrong completed trial count')
    if hashlib.sha256(data).hexdigest()!=proof['sha256']:
        raise ValueError(f'{file}: binary file SHA mismatch')
    if dict(Counter(data))!={int(k):v for k,v in proof['codes'].items()}:
        raise ValueError(f'{file}: histogram mismatch')
    seed=hashlib.sha256(b'MB200-20261129-B/m7').hexdigest()[:16]
    expected=subprocess.check_output([native,file,str(first),str(last),seed],text=True).strip()
    if expected!=proof['rolling_witness_hash']:
        raise ValueError(f'{file}: outcome or full witness transcript mismatch')
    return dict(first=first,last=last,sha256=proof['sha256'],witness_hash=expected)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--shard',type=Path,help='verify one completed shard JSON')
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        verifier=Path(td)/'oracle'
        subprocess.run(['cc','-std=c11','-O3',HERE/'m7_oracle.c','-o',verifier],check=True)
        if a.shard:
            records=[verify(a.shard,verifier)]
        else:
            index=json.loads((a.directory/'index.json').read_text())
            records=[]
            next_id=FIRST
            for listed in index['shards']:
                proof_path=(a.directory/listed['path']).with_suffix('.json')
                if listed!=json.loads(proof_path.read_text()):
                    raise ValueError(f'{proof_path}: differs from index')
                entry=verify(proof_path,verifier)
                if entry['first']!=next_id:raise ValueError(f'{proof_path}: interval gap')
                records.append(entry)
                next_id=entry['last']+1
            if next_id!=FIRST+TOTAL:raise ValueError('incomplete declared population')
    report=dict(rows=sum(r['last']-r['first']+1 for r in records),matched=len(records),
                bitwise_and_state_hash_match=True,shards=records)
    a.output.write_text(json.dumps(report,indent=2)+'\n')
    print(f"{report['rows']} outcome bytes and {len(records)} complete state transcripts matched")


if __name__=='__main__':
    main()

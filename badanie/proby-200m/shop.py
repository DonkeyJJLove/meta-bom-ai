"""Execute sharded purchase-resource checks against SQL exported from the pinned agent."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
AGENT = HERE.parents[1] / 'przyklady/agent-zamawiajacy'
sys.path.insert(0, str(AGENT))
import agent

SEED = 'MB200-20261129-B'
SEED32 = int.from_bytes(hashlib.sha256((SEED + '/shop').encode()).digest()[:4], 'little')


def digest(path):
    with path.open('rb') as data:
        return hashlib.file_digest(data, 'sha256').hexdigest()


def execute(first, last, app, schema, out):
    name = f'{first:08d}-{last:08d}.bin'
    raw = out / name
    info = raw.with_suffix('.json')
    if raw.exists() and info.exists():
        record = json.loads(info.read_text())
        sample = raw.with_suffix('.samples')
        valid = (record.get('first') == first and record.get('last') == last and
                 record.get('path') == name and record.get('size') == raw.stat().st_size == last-first+1 and
                 record.get('sha256') == digest(raw) and record.get('sample') == sample.name and
                 sample.is_file() and record.get('sample_sha256') == digest(sample))
        if valid:
            return record
        raise ValueError(f'Existing shard failed integrity verification: {raw}')
    tmp = raw.with_suffix('.partial')
    data = subprocess.check_output([app, str(first), str(last), schema, tmp, str(SEED32)], text=True)
    record = json.loads(data)
    if tmp.stat().st_size != last - first + 1:
        raise ValueError('Incomplete shard')
    tmp.replace(raw)
    sample=raw.with_suffix('.samples')
    tmp.with_name(tmp.name+'.samples').replace(sample)
    record.update(sample=sample.name, sample_sha256=digest(sample))
    record.update(path=name, size=raw.stat().st_size, sha256=digest(raw))
    temp_info = info.with_suffix('.json.partial')
    temp_info.write_text(json.dumps(record, indent=2) + '\n')
    temp_info.replace(info)
    return record


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output', type=Path)
    p.add_argument('--workers',type=int,default=3)
    p.add_argument('--count',type=int,default=50_000_000)
    p.add_argument('--shard-size',type=int,default=500_000)
    a = p.parse_args()
    if not 0 < a.count <= 50_000_000 or min(a.shard_size,a.workers)<1:
        p.error('invalid count or workers')
    a.output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as work:
        work=Path(work)
        app=work/'shop'
        # The fallback supports Linux installations shipping the runtime soname only.
        compiler=['cc','-O3','-std=c11','-Wno-deprecated-declarations',str(HERE/'shop.c'),'-o',str(app)]
        build=subprocess.run([*compiler,'-lsqlite3','-lcrypto'],capture_output=True)
        if build.returncode: subprocess.run([*compiler,'-l:libsqlite3.so.0','-lcrypto'],check=True)
        schema=work/'published.sql'
        schema.write_text(agent.SCHEMA+'\n'+';\n'.join(agent.ORDER_GUARDS)+';\n')
        config = dict(seed=SEED,seed32=SEED32, agent_sha256=digest(AGENT/'agent.py'),
                      schema_sha256=digest(schema), source_sha256=digest(HERE/'shop.c'))
        cfgpath=a.output/'config.json'
        if cfgpath.exists() and json.loads(cfgpath.read_text())!=config:
            raise ValueError('Existing outputs belong to a different source or seed')
        cfgpath.write_text(json.dumps(config,indent=2)+'\n')
        chunks=[(i,min(i+a.shard_size-1,a.count)) for i in range(1,a.count+1,a.shard_size)]
        with ThreadPoolExecutor(a.workers) as pool:
            jobs=[pool.submit(execute,first,last,app,schema,a.output) for first,last in chunks]
            shards=[]
            for j in jobs:
                result=j.result()
                shards.append(result)
                print('finished',result['last'],'failures',result['failures'],flush=True)
    totals=Counter()
    for item in shards:
        totals.update((a.output/item['path']).read_bytes())
    data=dict(**config,shards=shards,counts=dict(totals),rows=a.count,
              failures=sum(item['failures'] for item in shards))
    (a.output/'index.json').write_text(json.dumps(data,indent=2)+'\n')

if __name__=='__main__':main()

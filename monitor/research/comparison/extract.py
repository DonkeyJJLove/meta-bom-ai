"""Recreate first warnings and aligned encoder sufficient statistics, independent of reference outcomes."""
import argparse
import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT=Path(__file__).resolve().parent

def read_csv(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))

def dump(path, rows):
    with path.open('w',newline='') as stream:
        out=csv.DictWriter(stream,fieldnames=rows[0]);out.writeheader();out.writerows(rows)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('pregrasp',type=Path,help='unpacked previous SO-101 research ZIP')
    parser.add_argument('sources',type=Path,help='pinned middle27.mp4 and data19.parquet')
    parser.add_argument('--holdout',type=Path,default=ROOT.parent/'holdout/inputs.csv')
    parser.add_argument('--out',type=Path,default=ROOT)
    args=parser.parse_args()
    import duckdb
    sys.path.insert(0,str(args.pregrasp/'detector'))
    from causal import Monitor, collect_trajectory
    index=read_csv(args.holdout)
    points=defaultdict(list)
    for r in read_csv(ROOT/'holdout_points.csv'):
        points[int(r['episode'])].append(dict(object=r['object'],x=int(r['x']),y=int(r['y'])))
    source_sha=(args.pregrasp/'evaluation/source.sha256').read_text().splitlines()
    sums={name:sha for sha,name in (line.split() for line in source_sha)}
    for name in ('middle27.mp4','data19.parquet'):
        with (args.sources/name).open('rb') as stream:
            assert hashlib.file_digest(stream,'sha256').hexdigest()==sums[name],name
    by_episode=defaultdict(list)
    for r in read_csv(args.pregrasp/'detector/trace_aligned.csv'):
        by_episode[int(r['episode'])].append((int(r['frame']),r['pred']))
    old_mandates={int(r['episode']):r['expected'] for r in read_csv(args.pregrasp/'detector/registered.csv')}
    mandates=old_mandates.copy()
    def one(row):
        e=int(row['episode']);start=float(row['middle_start'])
        end=start+int(row['common_length'])/30
        track=collect_trajectory(args.sources/f"middle{row['middle_shard']}.mp4",start,end)
        m=Monitor(points[e])
        trace=[(f,m.step(f,(x,y,n) if x!='' else None)['pred']) for f,x,y,n in track]
        return e,row['expected'],trace
    with ThreadPoolExecutor(max_workers=3) as pool:
        for ep,expected,series in pool.map(one,index):
            by_episode[ep]=series;mandates[ep]=expected
    enc=defaultdict(dict)
    db=duckdb.connect()
    for ep,i,value in db.execute('select episode_index,frame_index,"observation.state"[6] from read_parquet(?) where episode_index in (select unnest(?)) order by 1,2',[str(args.sources/'data19.parquet'),list(mandates)]).fetchall():
        if value is not None and math.isfinite(value):
            enc[ep][i]=value
    result=[];predictions=[]
    for ep in sorted(by_episode):
        series=by_episode[ep]
        target=mandates[ep]
        a,obj=next(((f,p) for f,p in series if p and p!=target),(None,''))
        for f,p in series:
            if ep not in old_mandates:predictions.append(dict(episode=ep,frame=f,pred=p))
        for lag in (0,1,3):
            end=a-lag if a is not None else -1
            stream=enc[ep];a3=[stream.get(j) for j in range(end-2,end+1)]
            # All samples used by the running peak must share the same trajectory.
            valid=end>=2 and all(v is not None for v in a3) and all(j in stream for j in range(end+1))
            result.append(dict(episode=ep,cohort='regression' if ep in old_mandates else 'holdout',
                target=target,frames_analyzed=len(series),first_alarm='' if a is None else a,
                predicted=obj,encoder_lag_frames=lag,source='observation.state/gripper.pos',
                past_peak=max(stream[j] for j in range(end+1)) if valid else '',
                g_2=a3[0] if valid else '',g_1=a3[1] if valid else '',g_0=a3[2] if valid else ''))
    args.out.mkdir(parents=True,exist_ok=True)
    dump(args.out/'inputs.csv',result);dump(args.out/'holdout_prefix.csv',predictions)
    print('episodes',len(mandates),'holdout frames sampled',len(predictions))
if __name__=='__main__':main()

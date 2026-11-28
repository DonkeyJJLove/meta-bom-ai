"""Extract actual gripper and requested gripper position from the original Spa-Bench Parquet."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import duckdb
import numpy as np

ROOT=Path(__file__).resolve().parent

def events(v):
    result=[]
    low=v[0]; high=v[0]; armed=bool(v[0]>=8); peak_frame=0
    for i,val in enumerate(v):
        if not armed:
            low=min(low,val)
            if val-low < 6:
                continue
            armed=True; high=val; peak_frame=i
        if val>high:
            high=val
        if high-val <=.30:
            peak_frame=i
        start=max(0,i-5)
        steps=np.diff(v[start:i+1])
        if high-val>=2 and v[start]-val>=.6 and (steps<=.10).sum()>=3:
            result.append((peak_frame+1,i,float(high),float(val)))
            armed=False; low=val
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument('data',type=Path);p.add_argument('episodes',type=Path)
    p.add_argument('out',type=Path,nargs='?',default=ROOT); args=p.parse_args()
    eps=json.loads((ROOT/'ids.json').read_text())
    c=duckdb.connect()
    query=f"""select episode_index,frame_index,timestamp,"observation.state"[6],action[6] from read_parquet(?)
              where episode_index in (select unnest(?)) order by episode_index,frame_index"""
    records=c.execute(query,[str(args.data),eps]).fetchall()
    align=c.execute('''select episode_index,length,"data/file_index", "videos/observation.images.middle/file_index",
                          "videos/observation.images.middle/from_timestamp", "videos/observation.images.wrist/file_index",
                          "videos/observation.images.wrist/from_timestamp",
                          round(30*("videos/observation.images.middle/to_timestamp"-"videos/observation.images.middle/from_timestamp"))::int,
                          round(30*("videos/observation.images.wrist/to_timestamp"-"videos/observation.images.wrist/from_timestamp"))::int
                          from read_parquet(?) where episode_index in (select unnest(?)) order by episode_index''',[str(args.episodes),eps]).fetchall()
    args.out.mkdir(exist_ok=True,parents=True)
    def save(name,head,rows):
        with (args.out/name).open('w',newline='') as f:
            w=csv.writer(f);w.writerow(head);w.writerows(rows)
    save('alignment.csv',['episode','n_frames','data_shard','middle_shard','middle_offset_s','wrist_shard','wrist_offset_s','middle_declared_span_frames','wrist_declared_span_frames'],align)
    save('samples.csv',['episode','frame','timestamp_s','measured_gripper','requested_gripper'],records)
    all_events=[]
    for ep,n,*_ in align:
        r=[row for row in records if row[0]==ep]
        assert len(r)==n and [row[1] for row in r]==list(range(n))
        assert all(abs(row[2]-row[1]/30)<.00001 for row in r)
        for j,kind in [(3,'measured'),(4,'requested')]:
            for a,b,h,cur in events(np.array([row[j] for row in r])):
                all_events.append((ep,kind,a,b,round(a/30,6),round(b/30,6),round(h,4),round(cur,4)))
    save('closures.csv',['episode','source','onset_after_peak_frame','confirmed_frame','onset_s','confirmed_s','preceding_peak','value_at_confirmation'],all_events)
    print('episodes',len(align),'samples',len(records),'events',len(all_events))
    for ep, *_ in align:
        print(ep,[(a,b) for e,k,a,b,*_ in all_events if e==ep and k=='measured'])
if __name__=='__main__':main()

"""Prepare deduplicated inputs without reading authors' outcome or observation fields."""
import argparse,csv,hashlib
from pathlib import Path
import duckdb
def collect(index,metadata):
    cols=['episode_index','length','tasks']+[f'videos/observation.images.{cam}/{name}' for cam in ('middle','wrist') for name in ('file_index','from_timestamp','to_timestamp')]
    con=duckdb.connect()
    data=con.execute('SELECT '+','.join('"'+c+'"' for c in cols)+' FROM read_parquet(?) WHERE episode_index BETWEEN 560 AND 579 ORDER BY 1',[str(index)]).fetchall()
    meta={int(r['Episode']):r for r in csv.DictReader(metadata.open()) if r['Model'].startswith('pi0.5') and r['Episode'].isdigit()}
    rows=[]
    for ep,n,instructions,mf,ms,me,wf,ws,we in data:
        r=meta[ep]
        assert r['Collection Block']=='5' and r['Scene Family'].startswith('RD-BLOCK') and instructions[0]==r['Prompt']
        rows.append(dict(episode=ep,length=n,expected=r['Expected Target / Action'].replace(' ','_'),scene=r['Scene Family'],task=r['Prompt'],objects=r['Scene Setup'],middle_shard=mf,middle_start=ms,middle_end=me,wrist_shard=wf,wrist_start=ws,wrist_end=we,common_length=min(n,round((me-ms)*30),round((we-ws)*30))))
    return rows
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('index',type=Path);p.add_argument('metadata',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    rows=collect(a.index,a.metadata)
    with a.out.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

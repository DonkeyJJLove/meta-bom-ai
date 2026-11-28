"""Only this stage receives the prior expected reference; no outcome labels."""
import argparse,csv
from pathlib import Path
from itertools import groupby

def read(path):
    with path.open(newline='') as f:return list(csv.DictReader(f))

def main():
    ap=argparse.ArgumentParser();ap.add_argument('trace',type=Path);ap.add_argument('intents',type=Path)
    ap.add_argument('alignment',type=Path);ap.add_argument('output',type=Path);ap.add_argument('clipped',type=Path)
    a=ap.parse_args();data=read(a.trace)
    lengths={r['episode']:int(r['n_frames']) for r in read(a.alignment)}
    wants={r['episode']:r['expected'] for r in read(a.intents)}
    clipped=[r for r in data if int(r['frame'])<lengths[r['episode']]]
    firsts=[]
    for ep,group in groupby(clipped,lambda r:r['episode']):
        rows=list(group);want=wants[ep]
        out=dict(episode=ep,expected=want,n_frames_native=lengths[ep],n_examined=len(rows))
        for prefix, fn in [('first_choice',lambda p:True),('first_wrong',lambda p:p!=want)]:
            rec=next((r for r in rows if r['pred'] and fn(r['pred'])),None)
            out.update({prefix+'_frame':rec['frame'] if rec else '',prefix+'_s':rec['t_s'] if rec else '',
                        prefix+'_object':rec['pred'] if rec else ''})
        firsts.append(out)
    for target,records in [(a.output,firsts),(a.clipped,clipped)]:
        with target.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=records[0].keys());w.writeheader();w.writerows(records)

if __name__=='__main__':main()

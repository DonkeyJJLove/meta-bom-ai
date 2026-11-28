"""Run local passive video analysis on two pinned Spa-Bench middle-camera shards."""
import argparse
import csv
import io
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image

BASE = Path(__file__).resolve().parent
COLORS = ('red', 'green')
yy, xx = np.ogrid[:480,:640]
BOWL = ((xx - 441)/43)**2 + ((yy - 263)/28)**2 <= 1


def capture(video, timestamp):
    cmd = ['ffmpeg', '-loglevel','error','-ss',f'{timestamp:.8f}','-i',str(video),'-threads','1',
           '-frames:v','1','-f','image2pipe','-vcodec','png','-']
    out = subprocess.run(cmd,check=True,capture_output=True)
    return np.asarray(Image.open(io.BytesIO(out.stdout)).convert('HSV'))


def counts(im, centers):
    h,s,v = im.transpose(2,0,1)
    masks = [((h<=7)|(h>=246))&(s>=110)&(v>=43), (h>=105)&(h<=130)&(s>=120)&(v>=35)]
    out = {}
    for color,mask in zip(COLORS, masks):
        x,y = (int(centers[color+key]) for key in ('_x','_y'))
        out[color] = {'bowl':int(mask[BOWL].sum()), 'source':int(mask[y-17:y+18,x-17:x+18].sum())}
    return out


def get_sample(base, sample):
    valid=[]
    deltas={c: sample[c]['bowl']-base[c]['bowl'] for c in COLORS}
    for c,other in [('red','green'),('green','red')]:
        if (base[c]['source']>=45 and sample[c]['source']<=.55*base[c]['source'] and
            deltas[c]>=35 and deltas[c]>=1.7*max(deltas[other],0)):
            valid.append(c)
    return valid[0] if len(valid)==1 else 'UNKNOWN'


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('video_directory',type=Path)
    ap.add_argument('--out',type=Path, default=BASE/'evidence.json')
    args=ap.parse_args()
    centers={int(x['ep']):x for x in csv.DictReader((BASE/'centers.csv').open())}
    events=[]
    for item in json.loads((BASE/'episodes.json').read_text()):
        ep=item['ep']; vid=args.video_directory/f'middle{item["shard"]}.mp4'
        ref=counts(capture(vid,item['start']+.2), centers[ep])
        for mode,times in [('early',[item['start']+i/10 for i in (2,3,4,5,6)]),
                           ('end',[item['end']-i/4 for i in (5,4,3,2,1)])]:
            samples=[counts(capture(vid,t),centers[ep]) for t in times]
            votes=[get_sample(ref,s) for s in samples]
            pred=next((c for c in COLORS if votes.count(c)>=3),'UNKNOWN')
            events.append(dict(ep=ep,window=mode,original_time_s=times,base=ref,samples=samples,votes=votes,pred=pred))
    args.out.write_text(json.dumps(events,indent=2)+'\n')


if __name__=='__main__':
    main()

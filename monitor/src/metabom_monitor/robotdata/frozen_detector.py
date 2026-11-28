"""Causal camera-only approach monitor. Coordinate annotations refer to the first frame."""
import argparse,csv,json,subprocess,math
from pathlib import Path
from collections import deque
import numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter, label, find_objects

def camera_frames(path, start, end, stride=3):
    # Seek 0.1 native frame before the first indexed frame: include that frame
    # and not its immediate predecessor. Sampling is phase-locked to each episode.
    first=round(30*start); count=round(30*end)-first
    cmd=['ffmpeg','-nostdin','-loglevel','error','-threads','2','-ss',f'{max(0,(first-.1)/30):.9f}',
         '-i',str(path),'-vf',f"select=not(mod(n\\,{stride})),scale=320:240:flags=area",
         '-frames:v',str((count+stride-1)//stride),'-vsync','vfr','-f','rawvideo',
         '-pix_fmt','rgb24','-threads','1','pipe:1']
    p=subprocess.Popen(cmd,stdout=subprocess.PIPE)
    size=320*240*3
    try:
        for i in range(0,count,stride):
            data=p.stdout.read(size)
            if len(data)!=size: raise RuntimeError(f'Incomplete image at {path}, {first+i}, bytes={len(data)}')
            yield i,np.frombuffer(data,dtype=np.uint8).reshape(240,320,3)
    finally:
        p.stdout.close()
        if p.wait(): raise RuntimeError('ffmpeg failed')

def jaws(im):
    # Locate pigment on orange SO-101 jaws immediately adjacent to turquoise body.
    y0=56
    hsv=np.asarray(Image.fromarray(im[y0:]).convert('HSV'))
    h,s,v=(hsv[:,:,k] for k in range(3))
    orange=(h>=7)&(h<=23)&(s>=120)&(v>=57)
    cyan=(h>=122)&(h<=145)&(s>=110)&(v>=56)
    orange &= maximum_filter(cyan, size=23)
    if not orange.any(): return None
    groups,n=label(maximum_filter(orange,size=11))
    entries=[]
    for idx,sl in enumerate(find_objects(groups),1):
        if sl is None: continue
        ys,xs=np.nonzero((groups[sl]==idx)&orange[sl])
        if len(xs)<10: continue
        xs=xs+sl[1].start;ys=ys+sl[0].start
        if (xs.max()-xs.min())>49 or (ys.max()-ys.min())>42: continue
        entries.append((len(xs),float(np.median(xs)*2+1),float((np.percentile(ys,77)+y0)*2+1)))
    if not entries:return None
    n,x,y=max(entries)
    return x,y,n

class Monitor:
    def __init__(self, objects):
        self.objects=objects
        self.trail=deque(maxlen=4);self.initial=None
        self.candidate=None;self.count=0

    def step(self, frame, obs):
        rec=dict(frame=frame,t_s=round(frame/30,4),tip_x='',tip_y='',orange_n='',
                 proj_x='',proj_y='',candidate='',distance='',margin='',streak=0,pred='')
        if obs is None:
            self.trail.clear();self.count=0;self.candidate=None
            return rec
        x,y,n=obs
        rec.update(tip_x=round(x,2),tip_y=round(y,2),orange_n=n)
        if self.initial is None:self.initial=(x,y)
        self.trail.append((x,y))
        if len(self.trail)<4 or math.dist(self.initial,(x,y))<24:
            self.candidate=None;self.count=0;return rec
        prior=np.array(self.trail[0]); cur=np.array(self.trail[-1])
        velocity=(cur-prior)/.3
        delta=np.clip(.17*velocity,-17,17)
        px,py=cur+delta;py+=9
        rec.update(proj_x=round(px,2),proj_y=round(py,2))
        ranked=sorted((math.hypot(px-o['x'],py-o['y']),o['object']) for o in self.objects)
        d,name=ranked[0]
        margin=ranked[1][0]-d if len(ranked)>1 else 999
        rec.update(distance=round(d,2),margin=round(margin,2))
        if n<100 or d>32 or margin<12:
            self.candidate=None;self.count=0;return rec
        if self.candidate==name: self.count+=1
        else:self.candidate=name;self.count=1
        rec.update(candidate=name,streak=self.count)
        if self.count>=3:rec['pred']=name
        return rec

def collect_trajectory(video,start,end):
    return [[i,*(jaws(im) or ('','',''))] for i,im in camera_frames(video,start,end)]

def main():
    ap=argparse.ArgumentParser();ap.add_argument('mode',choices=('extract','predict'))
    ap.add_argument('--episodes',type=Path,required=True)
    ap.add_argument('--videos',type=Path);ap.add_argument('--points',type=Path)
    ap.add_argument('--out',type=Path,required=True);ap.add_argument('--tips',type=Path)
    args=ap.parse_args(); plan=json.loads(args.episodes.read_text())
    if args.mode=='extract':
        from concurrent.futures import ThreadPoolExecutor
        def one(row):
            return row['ep'],collect_trajectory(args.videos/f'middle{row["shard"]}.mp4',row['start'],row['end'])
        with ThreadPoolExecutor(max_workers=3) as pool:
            trajectories=dict(pool.map(one,plan))
        args.out.write_text(json.dumps(trajectories,separators=(',',':'))+'\n')
        return
    with args.points.open() as f: points=list(csv.DictReader(f))
    trajectories=json.loads(args.tips.read_text());rows=[]
    for ep in sorted(trajectories,key=int):
        objs=[dict(object=r['object'],x=float(r['x']),y=float(r['y'])) for r in points if str(r['episode'])==ep]
        if not objs:raise RuntimeError(f'No start annotations for episode {ep}')
        m=Monitor(objs)
        for i,x,y,n in trajectories[ep]:
            rows.append(dict(episode=ep,**m.step(i,(x,y,n) if x!='' else None)))
    with args.out.open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)

if __name__=='__main__':main()

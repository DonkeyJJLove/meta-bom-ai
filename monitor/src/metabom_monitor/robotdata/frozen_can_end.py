"""Optical readout without target, command, operator notes or robot state."""
import argparse, json, subprocess
from pathlib import Path
import numpy as np
from scipy.signal import correlate

def frame(video,ts):
    raw=subprocess.check_output(['ffmpeg','-loglevel','error','-threads','1','-ss',f'{ts:.6f}','-i',str(video),'-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-threads','1','pipe:1'])
    return np.frombuffer(raw,dtype=np.uint8).reshape(480,640,3)

def locate(im,pattern):
    # Normalized correlation after RGB blue–red transform: an empty white bowl is bluish on this camera.
    crop=im[200:440,50:615].astype(float)
    m=crop[:,:,2]-crop[:,:,0]; t=pattern.astype(float); t=t[:,:,2]-t[:,:,0]; t-=t.mean()
    h,w=t.shape; ones=np.ones_like(t)
    cov=correlate(m,t,mode='valid',method='fft')
    sq=correlate(m*m,ones,mode='valid',method='fft')
    su=correlate(m,ones,mode='valid',method='fft')
    corr=cov/np.sqrt(np.maximum(1e-6,(sq-su**2/t.size)*np.sum(t*t)))
    iy,ix=np.unravel_index(np.argmax(corr),corr.shape)
    return int(ix+50+w//2),int(iy+200+h//2),float(corr[iy,ix])

def count(im,x,y):
    yy,xx=np.ogrid[:im.shape[0],:im.shape[1]]
    region=((xx-x)/38)**2+((yy-y)/27)**2<=1
    r,g,b=im[region].astype(float).T
    red=int(np.sum((r>65)&(r>1.4*g)&(r>1.35*b)&(g<.55*r)))
    blue=int(np.sum((b>45)&(b>1.45*r)&(b>1.28*g)))
    label='red' if red>=120 and red>=2*blue else 'blue' if blue>=120 and blue>=2*red else '?'
    return [red,blue,label]

def evaluate(video, windows):
    pattern=frame(video,2)[222:305,388:496]
    rows=[]
    for item in windows:
        im=frame(video,item['start']+.2)
        x,y,score=locate(im,pattern)
        initial=count(im,x,y)
        readings=[count(frame(video,item['end']-offset),x,y) for offset in (1.2,.7,.2)]
        labels=[v[2] for v in readings]
        actual='?'
        if score>=.7 and initial[2]=='?':
            for color,other in [('red','blue'),('blue','red')]:
                if labels.count(color)>=2 and other not in labels:
                    actual=color
        rows.append(dict(**item,x=x,y=y,corr=round(score,4),initial=initial,
                         readings=readings,observed=actual))
    return rows

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('video');p.add_argument('output')
    a=p.parse_args(); root=Path(__file__).parent
    rows=evaluate(a.video,json.loads((root/'windows.json').read_text()))
    Path(a.output).write_text(json.dumps(rows,indent=2)+'\n')

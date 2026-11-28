"""Render paired views on a time grid independent of model output."""
import argparse,csv,subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np

def get(row,cam,fs,root,scale=None):
    a=round(float(row[cam+'_start'])*30); f0=fs[0]
    selection='+'.join('eq(n\\,'+str(x-f0)+')' for x in fs)
    filt="select="+selection
    if scale: filt+=','+scale[0]; w,h=scale[1:]
    else:w,h=640,480
    raw=subprocess.check_output(['ffmpeg','-loglevel','error','-nostdin','-threads','1','-ss',f'{(a+f0-.12)/30:.8f}','-i',str(root/(cam+row[cam+'_shard']+'.mp4')),'-vf',filt,'-frames:v',str(len(fs)),'-fps_mode','vfr','-threads','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    arr=np.frombuffer(raw,dtype=np.uint8).reshape((-1,h,w,3)); assert len(arr)==len(fs),(len(arr),len(fs))
    return [Image.fromarray(x) for x in arr]

def draw(row,root,dest,starter,step,bounds=None):
    ep=row['episode']; length=int(row['common_length'])
    if starter:
        img=get(row,'middle',[0],root)[0]; img.save(starter/f'{ep}.jpg',quality=96)
    lo,hi=(0,length-1) if not bounds else bounds
    hits=list(range(lo,hi+1,step));hits+=([] if hits[-1]==hi else [hi])
    mid=get(row,'middle',hits,root,('crop=500:290:55:125,scale=175:102',175,102))
    wrist=get(row,'wrist',hits,root,('scale=136:102',136,102))
    cols=4;cw,ch=311,117
    sheet=Image.new('RGB',(cw*cols,ch*((len(hits)+cols-1)//cols)),'white');d=ImageDraw.Draw(sheet)
    for i,(fr,m,w) in enumerate(zip(hits,mid,wrist)):
        x=(i%cols)*cw;y=(i//cols)*ch
        d.text((x,y),f'{ep}: {fr}',fill='black');sheet.paste(m,(x,y+14));sheet.paste(w,(x+175,y+14))
    sheet.save(dest/f'{ep}_{lo}_{hi}_{step}.jpg',quality=90)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('inputs',type=Path);p.add_argument('source',type=Path);p.add_argument('dest',type=Path);p.add_argument('--starts',type=Path);p.add_argument('--step',type=int,default=45);p.add_argument('--window',nargs=2,type=int);p.add_argument('--episodes',nargs='*',type=int);a=p.parse_args();a.dest.mkdir(parents=True,exist_ok=True)
    items=[r for r in csv.DictReader(a.inputs.open()) if not a.episodes or int(r['episode']) in a.episodes]
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(lambda r:draw(r,a.source,a.dest,a.starts,a.step,a.window),items))

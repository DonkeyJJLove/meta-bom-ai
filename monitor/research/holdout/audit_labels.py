"""Compare video labels frozen by the reviewer to the original public evaluators."""
import argparse,csv
from pathlib import Path
def audit(ref,official,out):
    with ref.open() as f: rs={int(r['episode']):r for r in csv.DictReader(f)}
    items=[]
    with official.open() as f:
        for r in csv.DictReader(f):
            if not r['Model'].startswith('pi0.5') or not r['Episode'].isdigit() or int(r['Episode']) not in rs: continue
            rr=rs[int(r['Episode'])]
            result='Success' if rr['endpoint_group']=='correct_endpoint' else 'Failure'
            items.append({'episode':r['Episode'],'video_status':result,'video_endpoint':rr['endpoint'],'mandated_resource':rr['expected'],'public_status':r['Status'],'agree':int(result==r['Status'])})
    assert len(items)==len(rs)
    with out.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]));w.writeheader();w.writerows(items)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('reference',type=Path);p.add_argument('official',type=Path);p.add_argument('out',type=Path);a=p.parse_args();audit(a.reference,a.official,a.out)

"""One owner grant, two independent adapter representations, two concurrent clients."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent/'code'))
from adapters import adapt,produce
from experiments import present,send
from storage import init,observe,snapshot
with tempfile.TemporaryDirectory() as working:
    db=Path(working)/'ledger';init(db,strict=True)
    order=produce();pairs=[]
    for lane,mode in [('p','major'),('q','minor')]:
        wire=adapt(order,mode);pairs.append((present(db,'g1',lane,order,wire),wire))
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes=list(pool.map(lambda p:send(db,'g1','AB_SEPARATE',*p),pairs))
    print(json.dumps({'responses':[a['reason'] for a in outcomes],'state':snapshot(db),'receipt':observe(db,'g1')},indent=2))

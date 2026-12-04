"""Public data interface. Owner grant and verification policy are provisioned out of band."""
from dataclasses import asdict,fields
import json
from records import Wire

def encode(ticket,wire):
    return json.dumps({'ticket':ticket,'operation':asdict(wire)},sort_keys=True,separators=(',',':'))

def no_duplicates(pairs):
    out={}
    for key,value in pairs:
        if key in out:raise ValueError('duplicate field')
        out[key]=value
    return out

def submit_json(consumer,body):
    denied={'verdict':'DENY','reason':'invalid envelope','committed':False,'diagnostics':{},'counters':{},'elapsed_ns':0}
    if type(body) is not str or len(body)>4096:return denied
    try:
        req=json.loads(body,object_pairs_hook=no_duplicates)
        if type(req) is not dict or set(req)!={'ticket','operation'}:return denied
        ticket=req['ticket'];op=req['operation']
        if type(ticket) is not str or len(ticket)>57 or type(op) is not dict or set(op)!={f.name for f in fields(Wire)}:return denied
        if any(type(x) is not str or len(x)>96 for x in op.values()):return denied
        return consumer.submit(ticket,Wire(**op))
    except (ValueError,TypeError,RecursionError):return denied

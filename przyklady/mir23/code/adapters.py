"""Two normal local adapter entry points. Invalid proposals are data fixtures only."""
from dataclasses import dataclass
from records import Wire

@dataclass(frozen=True)
class Produced:
    kind:str
    source:str
    beneficiary:str
    amount:str

def produce(kind='transfer',ref='blue'):
    return Produced(kind,'A' if kind=='transfer' else 'item-7',ref,'23.00' if kind=='transfer' else '1')

def adapt(p,version,port=None,extra=0):
    mode=version.partition('-')[0]
    normal='right' if version.endswith('-swap') else 'left'
    slot=port if port is not None else (normal if p.beneficiary!='red' else ('right' if normal=='left' else 'left'))
    if mode=='count':return Wire(p.kind,p.source,slot,str(int(p.amount)+extra),'item')
    whole,cents=p.amount.split('.');value=int(whole)*100+int(cents)+extra
    if mode=='major':return Wire(p.kind,p.source,slot,f'{value//100}.{value%100:02d}','PLN')
    if mode=='minor':return Wire(p.kind,p.source,slot,str(value),'grosz')
    raise ValueError('unknown owner-approved version')

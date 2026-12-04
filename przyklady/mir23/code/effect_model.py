"""B. Independent grammar and projection of the permitted interpreter's complete effects."""
from decimal import Decimal
from records import Effect

def parse(wire,mode):
    text=wire.value
    if not isinstance(text,str) or not text.isascii() or not 1<=len(text)<=12:return None
    unit={'major':'PLN','minor':'grosz','count':'item'}.get(mode.split('-')[0])
    if wire.unit!=unit:return None
    parts=text.split('.')
    if unit=='PLN':
        if len(parts)!=2 or not (1<=len(parts[0])<=8 and len(parts[1])==2):return None
    elif len(parts)!=1 or len(parts[0])>10:return None
    if not all(p.isdigit() for p in parts) or str(int(parts[0]))!=parts[0]:return None
    return int(Decimal(text)*(100 if unit=='PLN' else 1))

def predict(wire,mode,routes):
    q=parse(wire,mode)
    if (wire.kind=='reserve')!=(mode.split('-')[0]=='count') or q is None or wire.kind not in ('transfer','reserve') or wire.port not in ('left','right'):return frozenset()
    unit='PLN' if wire.kind=='transfer' else 'item'
    return frozenset(Effect(wire.kind,wire.source,target,q,unit,fee) for target,fee in routes)

def feasible_changes(plans, available, consumed):
    """Conditional on authorization; include the no-write outcome for a veto, failed commit or retry."""
    feasible = [p for p in plans if not consumed and available >= p.quantity + (p.fee if p.kind=='transfer' else 0)]
    return {'can_remain_unchanged': True, 'feasible_writes': sorted(feasible,key=repr)}

"""A. Typed relation across capture, adapter, wire, and its inverse; no resource balance or routing SQL."""
import re

def quantity(text, unit):
    if not isinstance(text,str) or len(text)>12: return None
    if unit=='PLN':
        match=re.fullmatch(r'(0|[1-9][0-9]{0,7})\.([0-9]{2})',text,flags=re.ASCII)
        return int(match[1])*100+int(match[2]) if match else None
    if unit in ('grosz','item') and re.fullmatch(r'0|[1-9][0-9]{0,9}',text,flags=re.ASCII):
        return int(text)
    return None

def inspect(capture,wire,grant,descriptor,pin=None):
    domain=('B','C')
    slots=('right','left') if descriptor.endswith('-swap') else ('left','right')
    forward=dict(zip(domain,slots))
    inverse={s:r for r,s in forward.items()}
    roots={'blue':{'B'},'red':{'C'},'pool':set(domain)}.get(capture['ref'],set())
    interpretations=sorted(roots)
    rebound=sorted(inverse[forward[r]] for r in roots)
    retained=sorted(roots & {inverse.get(wire.port)})
    expected_unit={'major':'PLN','minor':'grosz','count':'item'}.get(descriptor.split('-')[0])
    producer_unit='PLN' if grant['kind']=='transfer' else 'item'
    typed=((grant['kind']=='reserve')==(expected_unit=='item') and capture['source']==wire.source==grant['source'] and wire.kind==grant['kind'] and
           expected_unit==wire.unit and quantity(capture['amount'],producer_unit)==
           quantity(wire.value,wire.unit)==grant['amount'])
    obligation=grant['destination']
    if not typed or not roots or inverse.get(wire.port)!=obligation or obligation not in roots:
        status='DENY'
    elif roots=={obligation}:status='ALLOW'
    elif pin is None:status='UNKNOWN'
    else:status='ALLOW' if pin==obligation else 'DENY'
    return dict(status=status,origins=interpretations,wire_relation=inverse.get(wire.port),
                surviving_if_path_faithful=retained,round_trip=rebound,unanchored_cycle_lengths=[1,1],
                required_witness='original endpoint at capture' if len(roots)>1 else None)


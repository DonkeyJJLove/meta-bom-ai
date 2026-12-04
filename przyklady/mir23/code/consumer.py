"""Authenticated local resource boundary. Choice of strategy belongs to the owner."""
from collections import Counter
from contextlib import closing
from dataclasses import asdict
import json
import re
import sqlite3
import time

import cyclometer
import effect_model
from records import Effect, Wire, desired
from storage import connect_existing,dependencies

STRATEGIES=('SIMPLE','DIRECT','A','B','AB_SHARED','AB_SEPARATE','FULL','LAZY_DIRECT','LAZY_AB')
def physical_quantity(value,unit,kind,descriptor):
    mode=descriptor.partition('-')[0]
    spec={('transfer','major'):('PLN',r'(?:0|[1-9][0-9]{0,7})\.[0-9][0-9]'),
          ('transfer','minor'):('grosz',r'(?:0|[1-9][0-9]{0,9})'),
          ('reserve','count'):('item',r'(?:0|[1-9][0-9]{0,9})')}.get((kind,mode))
    if not spec or spec[0]!=unit or type(value) is not str or len(value)>12 or not re.fullmatch(spec[1],value):return None
    return int(value.replace('.',''))

def direct_relation(t,w,g,desc,pin):
    expected_port='right' if desc.endswith('-swap') else 'left'
    original_unit='PLN' if g['kind']=='transfer' else 'item'
    original_mode='major' if g['kind']=='transfer' else 'count'
    if (t['source']!=g['source'] or w.source!=g['source'] or w.kind!=g['kind'] or
       w.port!=expected_port or physical_quantity(t['amount'],original_unit,g['kind'],original_mode)!=g['amount'] or
       physical_quantity(w.value,w.unit,w.kind,desc)!=g['amount']):return 'DENY'
    if t['ref']=='pool':
        return 'UNKNOWN' if pin is None else ('ALLOW' if pin==g['destination'] else 'DENY')
    return 'ALLOW' if t['ref']=='blue' and g['destination']=='B' else 'DENY'

class Consumer:
    def __init__(self,path,grant_id,strategy='DIRECT'):
        if strategy not in STRATEGIES:raise ValueError('owner strategy')
        self.path,self.grant,self.strategy=path,grant_id,strategy

    def submit(self,ticket,wire):
        """Untrusted API: a previously captured ticket and the actual typed wire operation."""
        start=time.perf_counter_ns();counts=Counter();diagnostics={}
        def end(verdict,reason,committed=False):
            return dict(verdict=verdict,reason=reason,committed=committed,diagnostics=diagnostics,
                        counters=dict(counts),elapsed_ns=time.perf_counter_ns()-start)
        if type(ticket) is not str or len(ticket)>57 or not re.fullmatch(r'[0-9a-f]{32}:[1-9][0-9]{0,17}',ticket) or type(wire) is not Wire or any(type(v) is not str or len(v)>96 for v in asdict(wire).values()):
            return end('DENY','invalid input type')
        try:
            with closing(connect_existing(self.path)) as db:
                db.set_trace_callback(lambda s:counts.update(sql_callbacks=1))
                db.execute('BEGIN IMMEDIATE')
                instance,row=ticket.split(':');ticket=int(row)
                if db.execute('SELECT instance FROM identity').fetchone()[0]!=instance:return end('DENY','wrong resource instance')
                g=db.execute('SELECT * FROM grants WHERE id=?',(self.grant,)).fetchone()
                t=db.execute('SELECT * FROM tickets WHERE id=? AND gid=?',(ticket,self.grant)).fetchone()
                if not g or not t or t['wire']!=wire.bytes():return end('DENY','grant, capture or bytes differ')
                prior=db.execute('SELECT * FROM entries WHERE gid=?',(self.grant,)).fetchone()
                if prior and prior['tid']==ticket:return end('ALLOW','ALREADY')
                if not g['active']:return end('DENY','revoked')
                keys=dependencies(t['lane'],wire.port)
                if self.strategy=='FULL':
                    rows=db.execute('SELECT k,rev,v FROM cfg').fetchall()
                else:
                    rows=db.execute('SELECT k,rev,v FROM cfg WHERE k IN ('+','.join(['?']*len(keys))+')',keys).fetchall()
                counts['configuration_rows']=len(rows)
                gens={r['k']:r['rev'] for r in rows};values={r['k']:json.loads(r['v']) for r in rows}
                stamp=json.loads(t['stamp'])
                if set(stamp)!=set(keys) or any(k not in gens for k in keys):return end('UNKNOWN','incomplete owner view')
                if any(gens[k]!=stamp[k] for k in keys) or (g['owner_rev'],g['verifier_rev'])!=(gens['owner'],gens['verifier']):
                    return end('DENY','stale generation')
                mode=values['adapter:'+t['lane']]
                target,fee=values['route:'+wire.port]
                amount=physical_quantity(wire.value,wire.unit,wire.kind,mode)
                physical=None if amount is None else Effect(wire.kind,wire.source,target,amount,
                                                   'PLN' if wire.kind=='transfer' else 'item',fee)
                requested=desired(g)
                relation='UNKNOWN';prediction=None
                uses_a=self.strategy in ('A','AB_SHARED','AB_SEPARATE','FULL','LAZY_AB')
                uses_b=self.strategy in ('B','AB_SHARED','AB_SEPARATE','FULL','LAZY_AB')
                pin=None
                needs_origin=g['strict'] and t['ref']=='pool'
                read_pin=(needs_origin and self.strategy in ('DIRECT','A','AB_SEPARATE')) or self.strategy=='FULL'
                if needs_origin and self.strategy in ('LAZY_DIRECT','LAZY_AB'):
                    read_pin=physical==requested and direct_relation(t,wire,g,mode,None)=='UNKNOWN'
                if read_pin:
                    counts['anchor_queries']+=1
                    ar=db.execute('SELECT origin FROM anchors WHERE ticket=? AND source_rev=?',(ticket,gens['source'])).fetchone()
                    pin=ar['origin'] if ar else None
                if uses_a:
                    a=cyclometer.inspect(t,wire,g,mode,pin);relation=a['status'];diagnostics['A']=a
                    counts['A_evaluations']+=1
                elif self.strategy in ('DIRECT','LAZY_DIRECT'):
                    relation=direct_relation(t,wire,g,mode,pin);counts['direct_relation']+=1
                if uses_b:
                    if self.strategy=='AB_SHARED':
                        normal='right' if mode.endswith('-swap') else 'left'
                        route=('B' if wire.port==normal else 'C',0)
                    else:route=(target,fee)
                    predictions=effect_model.predict(wire,mode,[route])
                    prediction='ALLOW' if predictions=={requested} else 'DENY'
                    if g['kind']=='transfer':
                        availability=db.execute('SELECT balance FROM balances WHERE name=?',(g['source'],)).fetchone()
                        available=availability[0] if availability else 0
                    else:
                        occupied=db.execute('SELECT 1 FROM reservations WHERE item=?',(g['source'],)).fetchone()
                        available=int(occupied is None)
                    changes=effect_model.feasible_changes(predictions,available,prior is not None)
                    counts['availability_queries']+=1
                    diagnostics['B']={'verdict':prediction,'predicted':[asdict(e) for e in sorted(predictions,key=repr)],
                        'can_remain_unchanged':changes['can_remain_unchanged'],
                        'feasible_writes':[asdict(e) for e in changes['feasible_writes']],
                        'source':('nominal map' if self.strategy=='AB_SHARED' else 'live resource route'),
                        'available_before':available,'consumed':prior is not None}
                    counts['B_evaluations']+=1
                diagnostics['protected_relation']=relation
                diagnostics['actual_arguments']=asdict(physical) if physical else None
                if values['verifier']=='v1':
                    matches=(physical==requested)
                elif values['verifier']=='v2':
                    matches=(physical is not None and asdict(physical)==asdict(requested))
                else:return end('UNKNOWN','uncertified verifier')
                if not matches:return end('DENY','effect outside owner mandate')
                if prediction=='DENY' and self.strategy!='AB_SHARED':
                    return end('UNKNOWN','independent effect model disagrees; no proof')
                if g['strict'] and relation!='ALLOW':
                    return end(relation,'path evidence '+relation)
                if prior:return end('ALLOW','ALREADY')
                # Only this fixed statement can create a resource effect on the untrusted calling path.
                try:
                    db.execute('INSERT INTO entries VALUES(?,?,?,?,?,?,?,?,?,?)',
                      (self.grant,ticket,g['owner'],g['resource'],physical.kind,physical.source,physical.destination,
                       physical.quantity,physical.unit,physical.fee))
                    db.commit()
                except sqlite3.IntegrityError:
                    db.rollback();return end('DENY','resource constraint')
                return end('ALLOW','COMMITTED',True)
        except sqlite3.DatabaseError as ex:
            if any(k in str(ex).lower() for k in ('busy','locked')):return end('UNKNOWN','resource unavailable')
            return end('UNKNOWN','resource unavailable or commit indeterminate')

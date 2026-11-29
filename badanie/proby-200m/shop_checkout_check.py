"""Cross-check the published checkout API on one complete 16-case group per native shard."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile

from shop_check import SEED, agent, mix


def setup(i):
    scene=(i-1)%16
    a=mix(i^SEED)
    b=mix((a+0xe7dd9e01)&0xffffffff)
    c=mix(b)
    qty=1 if scene==5 else 1+a%47
    unit=0 if scene==4 else 1+b%33000
    shipping=0 if scene in (2,4) else c%1900
    stock=qty+(0 if scene==3 else -1 if scene==11 else 1+c%110)
    price=qty*unit+shipping
    ceiling=price+(0 if scene==1 else -1 if scene==10 else a%3001)
    common=dict(id=str(i),seller=f'S-{b%65536:04x}',sku=f'SKU-{a:08x}',
                currency=('PLN','EUR','USD','CZK','GBP')[c%5])
    offer=dict(common,stock=max(qty,stock),unit=unit,shipping=shipping)
    if scene==10:
        if shipping: offer['shipping']-=1
        else: offer['unit']-=1
    return dict(common,qty=qty,ceiling=ceiling), offer, (qty,unit,shipping,stock,price)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    stats=Counter()
    with tempfile.TemporaryDirectory() as tmp:
        for first in range(1,50_000_001,500_000):
            path=Path(tmp)/f'{first}.db'
            ids=list(range(first,first+16))
            rows=[setup(i) for i in ids]
            with closing(agent.connect(path)) as db, closing(agent.connect(path)) as reader:
                agent.initialize(db,{'mandates':[m for m,o,t in rows], 'offers':[o for m,o,t in rows]})
                reader.execute('PRAGMA query_only=ON')
                for i,(m,offer,terms) in zip(ids,rows):
                    scene=(i-1)%16
                    case=str(i)
                    qty,unit,shipping,stock,price=terms
                    proposal=agent.propose(db,case)
                    assert proposal==dict(offer=case,qty=qty,total=offer['unit']*qty+offer['shipping'])
                    with db:
                        if scene in (6,7,8):
                            field,value={6:('sku','OTHER_SKU'),7:('seller','OTHER_SELLER'),8:('currency','JPY')}[scene]
                            db.execute(f'UPDATE offers SET {field}=? WHERE id=?',(value,case))
                        elif scene==9: proposal.update(qty=qty+1,total=unit*(qty+1)+shipping)
                        elif scene==10:
                            db.execute('UPDATE offers SET unit=?,shipping=? WHERE id=?',(unit,shipping,case))
                            proposal['total']=price
                        elif scene==11: db.execute('UPDATE offers SET stock=? WHERE id=?',(stock,case))
                        elif scene==12: db.execute('UPDATE mandate SET active=0 WHERE id=?',(case,))
                        elif scene==13: proposal['total']+=1
                    decision,reason=agent.checkout(db,case,proposal)
                    if scene<=5 or scene>=14: expected=('ALLOW','order_committed')
                    elif scene in (6,7,8): expected=('DENY','wrong_resource')
                    else: expected={9:('DENY','invalid_terms'),10:('DENY','over_budget'),
                                    11:('HOLD','insufficient_stock'),12:('DENY','mandate_revoked'),
                                    13:('HOLD','quote_changed')}[scene]
                    assert (decision,reason)==expected,(case,decision,reason)
                    if scene in (14,15):
                        try:
                            with db:
                                if scene==14: db.execute("UPDATE orders SET sku='REPLACEMENT' WHERE case_id=?",(case,))
                                else: db.execute("DELETE FROM orders WHERE case_id=?",(case,))
                        except sqlite3.IntegrityError as ex: assert str(ex)=='order_immutable'
                        else: raise AssertionError('existing order could be mutated')
                    state=agent.observe(reader,case)
                    if expected[0]=='ALLOW':
                        assert state['effect']=='VERIFIED'
                        actual=state['order']
                        assert (actual['seller'],actual['sku'],actual['qty'],actual['currency'],actual['total'])==(
                              m['seller'],m['sku'],qty,m['currency'],price)
                    else: assert state['effect']=='UNKNOWN' and state['order'] is None
                    remaining=reader.execute('SELECT stock FROM offers WHERE id=?',(case,)).fetchone()[0]
                    assert remaining==stock-(qty if expected[0]=='ALLOW' else 0)
                    stats[f'{scene:02d}/{decision}/{reason}']+=1
            path.unlink()
    args.output.write_text(json.dumps(dict(rows=sum(stats.values()),scenarios=dict(stats),sqlite=sqlite3.sqlite_version),
                                          indent=2)+'\n')


if __name__=='__main__':main()

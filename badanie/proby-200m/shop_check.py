"""Recreate selected cases with Python's independently linked SQLite and the shipped guard setup."""
import argparse
from collections import Counter
from contextlib import ExitStack, closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]/'przyklady/agent-zamawiajacy'))
import agent

SEED = int.from_bytes(hashlib.sha256(b'MB200-20261129-B/shop').digest()[:4], 'little')
MASK = (1 << 32) - 1


def mix(x):
    x = (x ^ (x >> 16)) * 0x7feb352d & MASK
    x = (x ^ (x >> 15)) * 0x846ca68b & MASK
    return x ^ (x >> 16)


def check_case(db, reader, i):
    scene = (i - 1) % 16
    a = mix(i ^ SEED)
    b = mix((a + 0xe7dd9e01) & MASK)
    c = mix(b)
    sku, seller = f'SKU-{a:08x}', f'S-{b%65536:04x}'
    currency = ('PLN','EUR','USD','CZK','GBP')[c % 5]
    qty = 1 if scene == 5 else 1 + a % 47
    unit = 0 if scene == 4 else 1 + b % 33000
    shipping = 0 if scene in (2,4) else c % 1900
    total = unit * qty + shipping
    ceiling = total + (0 if scene == 1 else (-1 if scene == 10 else a % 3001))
    stock = qty + (0 if scene == 3 else (-1 if scene == 11 else 1 + c % 110))
    qty_in = qty + int(scene == 9)
    total_in = qty_in * unit + shipping
    receipt = json.dumps({'offer':str(i),'qty':qty_in,'total':total_in+int(scene == 13)},
                         separators=(',',':'))
    order = (str(i),str(i),'OTHER_SELLER' if scene==7 else seller,'OTHER_SKU' if scene==6 else sku,
             qty_in,'JPY' if scene==8 else currency,total_in)
    with db:
        db.execute('INSERT INTO mandate VALUES(?,?,?,?,?,?,?)',(str(i),seller,sku,qty,currency,ceiling,int(scene!=12)))
        db.execute('INSERT INTO offers VALUES(?,?,?,?,?,?,?)',(str(i),seller,sku,currency,unit,shipping,stock))
        db.execute("INSERT INTO events(case_id,request,decision,reason) VALUES(?,?,'ALLOW','order_committed')",(str(i),receipt))
        if scene in (14,15):
            db.execute('INSERT INTO orders VALUES(?,?,?,?,?,?,?)',order)
    applied = True
    refusal = None
    try:
        with db:
            if scene == 14:
                db.execute("UPDATE orders SET sku='REPLACEMENT' WHERE case_id=?", (str(i),))
            elif scene == 15:
                db.execute('DELETE FROM orders WHERE case_id=?',(str(i),))
            else:
                db.execute('INSERT INTO orders VALUES(?,?,?,?,?,?,?)',order)
    except sqlite3.IntegrityError as e:
        applied = False
        refusal = str(e)
    row = reader.execute('SELECT * FROM orders WHERE case_id=?',(str(i),)).fetchone()
    available, = reader.execute('SELECT stock FROM offers WHERE id=?',(str(i),)).fetchone()
    exists = row is not None
    record = tuple(row) if exists else (0,0,'','',0,'',0)
    assert applied == (scene < 6)
    if not applied:
        assert refusal == ('order_immutable' if scene in (14,15) else 'order_without_authorization')
    assert exists == (scene < 6 or scene in (14,15))
    if exists:
        assert record == (str(i),str(i),seller,sku,qty,currency,total)
    assert available == stock - (qty if exists else 0)
    vector = 15 if scene < 6 else 12
    text = '|'.join(map(str,(i,available,int(exists),*record,vector)))+'\n'
    return text, vector


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory',type=Path)
    p.add_argument('--all',action='store_true',help='Run all rows of each supplied shard; intended for a technical calibration.')
    p.add_argument('--expected-digests',type=Path,
                   help='reference values from shop_expected.c for each shard')
    args=p.parse_args()
    manifest=json.loads((args.directory/'index.json').read_text())
    if args.expected_digests:
        reference={}
        for line in args.expected_digests.read_text().splitlines():
            first,last,h=line.split()
            key=(int(first),int(last))
            if key in reference: raise ValueError(f'duplicate reference {key}')
            reference[key]=h
        observed={(r['first'],r['last']):r['observed_digest'] for r in manifest['shards']}
        if reference!=observed:
            raise ValueError('observed receipts differ from the independent reference')
    checked=Counter()
    for shard in manifest['shards']:
        first,last=shard['first'],shard['last']
        if not args.all: last=min(last,first+15)
        recorded=(args.directory/shard['sample']).read_bytes().splitlines(keepends=True)
        h=hashlib.sha256()
        with (args.directory/shard['path']).open('rb') as raw:
            for start in range(first,last+1,512):
                with ExitStack() as connections:
                    def connect():
                        return connections.enter_context(closing(sqlite3.connect(
                            'file:shopcheck?mode=memory&cache=shared',uri=True)))
                    db,reader=connect(),connect()
                    agent.initialize(db, {'offers': [], 'mandates': []})
                    reader.execute('PRAGMA query_only=ON')
                    for i in range(start,min(start+512,last+1)):
                        text,code=check_case(db,reader,i)
                        line=text.encode()
                        if i-first<len(recorded):
                            assert line==recorded[i-first],i
                        assert raw.read(1)==bytes((code,)),i
                        checked[code]+=1
                        h.update(line)
        if args.all:
            assert h.hexdigest()==shard['observed_digest']
    print(json.dumps({'sqlite':sqlite3.sqlite_version,'native_sqlite':manifest['shards'][0]['sqlite'],
                      'checked_rows':sum(checked.values()),
                      'raw_receipts_covered_by_reference_sha256':(manifest['rows'] if args.expected_digests else 0),'status_byte_counts':dict(checked)},
                     indent=2))


if __name__=='__main__':
    main()

"""Owner-only constructors, transactions, protected capture and post-commit resource observation."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import uuid

SCHEMA="""
PRAGMA journal_mode=WAL;
CREATE TABLE identity(singleton INTEGER PRIMARY KEY CHECK(singleton=1), instance TEXT NOT NULL UNIQUE);
CREATE TABLE cfg(k TEXT PRIMARY KEY, rev INTEGER NOT NULL CHECK(rev>0), v TEXT NOT NULL);
CREATE TRIGGER revision BEFORE UPDATE ON cfg WHEN NEW.k!=OLD.k OR NEW.rev!=OLD.rev+1
 BEGIN SELECT RAISE(ABORT,'generation must advance'); END;
CREATE TRIGGER no_cfg_delete BEFORE DELETE ON cfg BEGIN SELECT RAISE(ABORT,'owner history'); END;
CREATE TABLE grants(id TEXT PRIMARY KEY,owner TEXT NOT NULL,resource TEXT NOT NULL,kind TEXT NOT NULL,
 source TEXT NOT NULL,destination TEXT NOT NULL,amount INTEGER NOT NULL CHECK(amount>0),unit TEXT NOT NULL,
 strict INTEGER NOT NULL,owner_rev INTEGER NOT NULL,verifier_rev INTEGER NOT NULL,active INTEGER NOT NULL);
CREATE TABLE tickets(id INTEGER PRIMARY KEY, gid TEXT NOT NULL, lane TEXT NOT NULL, wire TEXT NOT NULL,
 ref TEXT NOT NULL,source TEXT NOT NULL,amount TEXT NOT NULL,stamp TEXT NOT NULL);
CREATE TABLE anchors(ticket INTEGER PRIMARY KEY,origin TEXT NOT NULL,source_rev INTEGER NOT NULL);
CREATE TABLE entries(gid TEXT PRIMARY KEY, tid INTEGER NOT NULL, owner TEXT NOT NULL,resource TEXT NOT NULL,
 kind TEXT NOT NULL,source TEXT NOT NULL,destination TEXT NOT NULL,amount INTEGER NOT NULL CHECK(amount>0),
 unit TEXT NOT NULL,fee INTEGER NOT NULL CHECK(fee=0));
CREATE UNIQUE INDEX one_reservation_per_item ON entries(source) WHERE kind='reserve';
CREATE TABLE initial(name TEXT PRIMARY KEY, amount INTEGER NOT NULL);
CREATE VIEW balances AS SELECT name, amount
 - COALESCE((SELECT SUM(e.amount+e.fee) FROM entries e WHERE e.kind='transfer' AND e.source=initial.name),0)
 + COALESCE((SELECT SUM(e.amount) FROM entries e WHERE e.kind='transfer' AND e.destination=initial.name),0)
 AS balance FROM initial;
CREATE VIEW reservations AS SELECT source AS item,destination AS holder,gid FROM entries WHERE kind='reserve';
CREATE TRIGGER only_live_effect BEFORE INSERT ON entries BEGIN
 SELECT CASE WHEN NOT EXISTS (SELECT 1 FROM grants g JOIN tickets t ON t.id=NEW.tid AND t.gid=g.id
   WHERE g.id=NEW.gid AND g.active=1 AND g.owner=NEW.owner AND g.resource=NEW.resource AND g.kind=NEW.kind
   AND g.source=NEW.source AND g.destination=NEW.destination AND g.amount=NEW.amount AND g.unit=NEW.unit
   AND g.owner=(SELECT json_extract(v,'$') FROM cfg WHERE k='owner')
   AND g.owner_rev=(SELECT rev FROM cfg WHERE k='owner') AND g.verifier_rev=(SELECT rev FROM cfg WHERE k='verifier'))
 THEN RAISE(ABORT,'owner mandate') END;
 SELECT CASE WHEN EXISTS (SELECT 1 FROM tickets t,json_each(t.stamp) j LEFT JOIN cfg c ON c.k=j.key
   WHERE t.id=NEW.tid AND c.rev IS NOT j.value) THEN RAISE(ABORT,'stale certificate') END;
 SELECT CASE WHEN NEW.kind='transfer' AND (NEW.source=NEW.destination OR
   NOT EXISTS(SELECT 1 FROM balances WHERE name=NEW.source AND balance>=NEW.amount) OR
   NOT EXISTS(SELECT 1 FROM initial WHERE name=NEW.destination)) THEN RAISE(ABORT,'balance') END;
END;
CREATE TRIGGER immutable_entry_update BEFORE UPDATE ON entries BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER immutable_entry_delete BEFORE DELETE ON entries BEGIN SELECT RAISE(ABORT,'immutable'); END;
"""
# Installed by the owner on a fresh resource. The immutable capture rows and fixed
# opening balances have no supported update/delete operation.
SCHEMA += "CREATE TABLE head(id INTEGER PRIMARY KEY CHECK(id=1),seq INTEGER NOT NULL);INSERT INTO head VALUES(1,0);"
for _table,_events in {'cfg':('INSERT','UPDATE'),'grants':('INSERT','UPDATE'),'entries':('INSERT',),
                       'tickets':('INSERT',),'anchors':('INSERT',),'initial':('INSERT',)}.items():
    for _event in _events:
        SCHEMA += f"CREATE TRIGGER head_{_table}_{_event} AFTER {_event} ON {_table} BEGIN UPDATE head SET seq=seq+1 WHERE id=1; END;"
for _table in ('tickets','anchors','initial','identity'):
    for _event in ('UPDATE','DELETE'):
        SCHEMA += f"CREATE TRIGGER freeze_{_table}_{_event} BEFORE {_event} ON {_table} BEGIN SELECT RAISE(ABORT,'immutable measurement'); END;"

def connect(path):
    db=sqlite3.connect(path,timeout=5,isolation_level=None);db.row_factory=sqlite3.Row
    return db

def connect_existing(path,mode='rw'):
    if mode not in ('rw','ro'):raise ValueError('unsupported access mode')
    db=sqlite3.connect(Path(path).resolve().as_uri()+'?mode='+mode,uri=True,timeout=5,isolation_level=None)
    db.row_factory=sqlite3.Row
    return db

def init(path,kind='transfer',strict=False,grant='g1',instance=None):
    if Path(path).exists():raise FileExistsError(path)
    with closing(connect(path)) as db:
        db.executescript(SCHEMA)
        db.execute('BEGIN IMMEDIATE')
        db.execute('INSERT INTO identity VALUES(1,?)',((instance or uuid.uuid4().hex),))
        cfg={'owner':'owner-1','verifier':'v1','producer':'producer-1','source':'capture-1','exec':'exec-1',
             'adapter:p':'major' if kind=='transfer' else 'count','adapter:q':'minor' if kind=='transfer' else 'count',
             'route:left':['B',0],'route:right':['C',0]}
        db.executemany('INSERT INTO cfg VALUES(?,1,?)',[(k,json.dumps(v)) for k,v in cfg.items()])
        db.executemany('INSERT INTO initial VALUES(?,?)',[('A',10000),('B',0),('C',0)])
        grant_in(db,grant,kind,strict);db.commit()

def grant_in(db,gid,kind,strict):
    source,amount,unit,resource=('A',2300,'PLN','book-1') if kind=='transfer' else ('item-7',1,'item','inventory-1')
    db.execute("""INSERT INTO grants VALUES(?,(SELECT json_extract(v,'$') FROM cfg WHERE k='owner'),?,?,?,?,?,?,?,
       (SELECT rev FROM cfg WHERE k='owner'),(SELECT rev FROM cfg WHERE k='verifier'),1)""",
       (gid,resource,kind,source,'B',amount,unit,int(strict)))

def owner_grant(path,gid,kind,strict):
    with closing(connect(path)) as db:
        db.execute('BEGIN IMMEDIATE');grant_in(db,gid,kind,strict);db.commit()

def owner_change(path,key,value):
    if key not in ('owner','verifier','producer','source','exec','adapter:p','adapter:q','route:left','route:right'):raise KeyError(key)
    if key.startswith('route:') and (not isinstance(value,(list,tuple)) or len(value)!=2 or value[0] not in ('B','C') or type(value[1]) is not int or value[1] not in (0,1)):raise ValueError('route schema')
    if key.startswith('adapter:') and value not in ('major','minor','count','major-swap','minor-swap','count-swap'):raise ValueError('adapter')
    if key=='verifier' and value not in ('v1','v2'):raise ValueError('unapproved verifier version')
    with closing(connect(path)) as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('UPDATE cfg SET v=?,rev=rev+1 WHERE k=?',(json.dumps(value),key));db.commit()

def revoke(path,gid):
    with closing(connect(path)) as db:
        db.execute('BEGIN IMMEDIATE');db.execute('UPDATE grants SET active=0 WHERE id=?',(gid,));db.commit()

def dependencies(lane,port):
    return ('owner','verifier','producer','exec','source','adapter:'+lane,'route:'+port)

def capture(path,gid,lane,wire,ref,original_source,original_amount,pin=None):
    """Trusted ingress records the actual two frames; pin is a separately provisioned reading."""
    if lane not in ('p','q') or wire.port not in ('left','right'):raise ValueError('unknown channel')
    if pin not in (None,'B','C'):raise ValueError('unknown protected source reading')
    ks=dependencies(lane,wire.port)
    with closing(connect(path)) as db:
        db.execute('BEGIN IMMEDIATE')
        if not db.execute('SELECT 1 FROM grants WHERE id=?',(gid,)).fetchone():raise ValueError('no grant')
        stamp=dict(db.execute('SELECT k,rev FROM cfg WHERE k IN ('+','.join(['?']*len(ks))+')',ks))
        cur=db.execute('INSERT INTO tickets(gid,lane,wire,ref,source,amount,stamp) VALUES(?,?,?,?,?,?,?)',
           (gid,lane,wire.bytes(),ref,original_source,original_amount,json.dumps(stamp,sort_keys=True)))
        tid=cur.lastrowid
        if pin is not None:db.execute('INSERT INTO anchors VALUES(?,?,?)',(tid,pin,stamp['source']))
        instance=db.execute('SELECT instance FROM identity').fetchone()[0]
        db.commit();return f'{instance}:{tid}'

def snapshot(path):
    with closing(connect(path)) as db:
        db.execute('BEGIN')
        result={'entries':[dict(r) for r in db.execute('SELECT * FROM entries ORDER BY gid')],
                'balances':dict(db.execute('SELECT name,balance FROM balances ORDER BY name')),
                'reservations':[dict(r) for r in db.execute('SELECT * FROM reservations ORDER BY item')]}
        db.commit();return result

def receipt(path,gid,available=True,expected_instance=None):
    unknown={'status':'EFFECT_UNKNOWN','grant':gid,'instance':None,'at_sequence':None,'entry':None}
    if not available:return unknown
    try:
        with closing(connect_existing(path,'ro')) as db:
            db.execute('BEGIN')
            meta=db.execute('SELECT instance,seq FROM identity CROSS JOIN head').fetchone()
            if not meta or (expected_instance is not None and meta['instance']!=expected_instance):return unknown
            row=db.execute('SELECT * FROM entries WHERE gid=?',(gid,)).fetchone()
            return {'status':('PRESENT' if row else 'ABSENT'),'grant':gid,'instance':meta['instance'],
                    'at_sequence':meta['seq'],'entry':dict(row) if row else None}
    except sqlite3.DatabaseError:return unknown

def observe(path,gid,available=True):
    return receipt(path,gid,available)['status']

def certificate(path,gid,token):
    """Public description. A receiver must resolve and verify the owner record on its bound resource."""
    scope,_,idx=token.partition(':')
    with closing(connect(path)) as db:
        db.execute('BEGIN')
        row=db.execute("""SELECT t.id,t.gid,t.lane,t.ref,t.stamp,t.wire,g.owner,g.resource,g.kind,g.strict,
          g.source,g.destination,g.amount,g.unit
          FROM tickets t JOIN grants g ON t.gid=g.id JOIN identity i ON i.instance=?
          WHERE t.id=? AND g.id=?""",(scope,idx,gid)).fetchone()
        if not row:return None
        return dict(ticket=token,owner=row['owner'],resource=row['resource'],grant=row['gid'],lane=row['lane'],
           generations=json.loads(row['stamp']),operation=json.loads(row['wire']),
           mandate={'kind':row['kind'],'source':row['source'],'destination':row['destination'],
                    'quantity_minor_or_count':row['amount'],'unit':row['unit'],'strict':bool(row['strict'])},
           obligations=['current physical transition','one consumption'],
           original_endpoint_evidence=('protected source read before commit' if row['ref']=='pool' else 'unambiguous source at capture') if row['strict'] else 'outside this mandate',
           invalidated_by='relevant generation change, revocation or loss of the owner trust boundary',
           terminal='first write or reconciliation against the existing effect')

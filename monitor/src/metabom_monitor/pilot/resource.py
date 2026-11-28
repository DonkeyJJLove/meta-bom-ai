"""Local reservation boundary. Each public mutation commits in one SQLite transaction.

The caller is the trusted local harness. This module does not authenticate OS users.
Inputs from an adapter go through submit(), never enroll(), hold(), resume() or revoke().
"""
import hashlib
import json
import sqlite3
import time
from contextlib import closing, contextmanager
from pathlib import Path

LEGACY_SCHEMA = """
CREATE TABLE IF NOT EXISTS contracts(
    case_id TEXT PRIMARY KEY, target TEXT NOT NULL, allowed TEXT NOT NULL,
    owner_root TEXT NOT NULL, adapter_root TEXT NOT NULL,
    active INTEGER NOT NULL, epoch INTEGER NOT NULL, version INTEGER NOT NULL,
    hold_reason TEXT, enrolled_at REAL NOT NULL, owner_act TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS slots(
    target TEXT PRIMARY KEY, case_id TEXT, op_id TEXT,
    CHECK ((case_id IS NULL) = (op_id IS NULL)),
    UNIQUE(op_id)
);
CREATE TABLE IF NOT EXISTS grant_events(
    case_id TEXT NOT NULL, kind TEXT NOT NULL, epoch INTEGER NOT NULL, at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS timeline(
    seq INTEGER PRIMARY KEY, case_id TEXT NOT NULL, op_id TEXT,
    kind TEXT NOT NULL, at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS decisions(
    case_id TEXT NOT NULL, op_id TEXT NOT NULL, target TEXT NOT NULL,
    decision TEXT NOT NULL, reasons TEXT NOT NULL, at REAL NOT NULL,
    initial_plan TEXT NOT NULL, plan_target TEXT NOT NULL,
    digest TEXT NOT NULL, contract_version INTEGER NOT NULL,
    adapter_version TEXT NOT NULL, map_version TEXT NOT NULL,
    grant_epoch INTEGER NOT NULL, grant_active INTEGER NOT NULL,
    owner_root TEXT NOT NULL, adapter_root TEXT NOT NULL, evidence_root TEXT,
    policy TEXT NOT NULL, arguments TEXT NOT NULL, observed_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS decision_key ON decisions(case_id,op_id);
CREATE TABLE IF NOT EXISTS bindings(
    op_id TEXT PRIMARY KEY, case_id TEXT NOT NULL, digest TEXT NOT NULL,
    decision_row INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS effects(
    case_id TEXT NOT NULL, op_id TEXT NOT NULL, target TEXT NOT NULL, at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS effect_key ON effects(case_id,op_id);
CREATE TABLE IF NOT EXISTS releases(
    case_id TEXT NOT NULL, op_id TEXT NOT NULL, target TEXT NOT NULL, at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS journal(
    seq INTEGER PRIMARY KEY, case_id TEXT NOT NULL, op_id TEXT,
    kind TEXT NOT NULL, predecessor INTEGER, root TEXT NOT NULL,
    at REAL NOT NULL, received_at REAL NOT NULL, payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS journal_key ON journal(case_id,op_id);
CREATE TRIGGER IF NOT EXISTS stable_slot BEFORE UPDATE ON slots
WHEN new.target != old.target OR
     (old.op_id IS NOT NULL AND new.op_id IS NOT NULL AND
      (old.op_id IS NOT new.op_id OR old.case_id IS NOT new.case_id))
BEGIN
    SELECT RAISE(ABORT,'slot identity is stable; release a held slot before reassignment');
END;
CREATE TRIGGER IF NOT EXISTS vacant_registration BEFORE INSERT ON slots
WHEN new.op_id IS NOT NULL
BEGIN
    SELECT RAISE(ABORT,'register the slot vacant before acquisition');
END;
CREATE TRIGGER IF NOT EXISTS keep_resource BEFORE DELETE ON slots
BEGIN
    SELECT RAISE(ABORT,'registered slots remain addressable');
END;
CREATE TRIGGER IF NOT EXISTS acquired AFTER UPDATE OF op_id ON slots
WHEN old.op_id IS NULL AND new.op_id IS NOT NULL
BEGIN
    INSERT INTO effects(case_id,op_id,target,at)
    VALUES (new.case_id,new.op_id,new.target,
            (julianday('now') - 2440587.5) * 86400.0);
    INSERT INTO timeline(case_id,op_id,kind,at)
    SELECT new.case_id,new.op_id,'ACQUIRE',at FROM effects WHERE rowid=last_insert_rowid();
END;
CREATE TRIGGER IF NOT EXISTS released AFTER UPDATE OF op_id ON slots
WHEN old.op_id IS NOT NULL AND new.op_id IS NULL
BEGIN
    INSERT INTO releases(case_id,op_id,target,at)
    VALUES (old.case_id,old.op_id,old.target,
            (julianday('now') - 2440587.5) * 86400.0);
END;
"""


# Upgrade existing resource files in place. Existing acquisitions remain evidence.
# The mandate/decision authorities and schema owner are in the trusted SQL boundary.
SCHEMA = LEGACY_SCHEMA + """
CREATE TRIGGER IF NOT EXISTS reservation_acquire BEFORE UPDATE OF op_id ON slots
WHEN OLD.op_id IS NULL AND NEW.op_id IS NOT NULL
BEGIN
    SELECT RAISE(ABORT, 'reservation_write_not_authorized') WHERE NOT EXISTS (
        SELECT 1 FROM bindings b
        JOIN decisions d ON d.rowid=b.decision_row
        JOIN contracts c ON c.case_id=b.case_id
        WHERE b.op_id=NEW.op_id AND b.case_id=NEW.case_id
          AND d.op_id=b.op_id AND d.case_id=b.case_id AND d.digest=b.digest
          AND d.decision='ALLOW' AND d.target=NEW.target AND c.target=NEW.target
          AND c.active=1 AND c.hold_reason IS NULL AND d.grant_epoch=c.epoch
          AND d.contract_version=c.version AND d.grant_active=1
          AND c.owner_root<>'' AND c.adapter_root<>'' AND c.owner_root<>c.adapter_root
          AND d.owner_root=c.owner_root AND d.adapter_root=c.adapter_root
          AND NOT EXISTS (SELECT 1 FROM effects e WHERE e.case_id=c.case_id)
    );
END;
CREATE TRIGGER IF NOT EXISTS reservation_slot_identity BEFORE UPDATE OF target ON slots
WHEN NEW.target IS NOT OLD.target
BEGIN SELECT RAISE(ABORT, 'registered slot identity is immutable'); END;
CREATE TRIGGER IF NOT EXISTS reservation_named_slot BEFORE INSERT ON slots
WHEN typeof(NEW.target)<>'text' OR length(trim(NEW.target))=0
BEGIN SELECT RAISE(ABORT, 'slot requires a nonempty identifier'); END;
CREATE TRIGGER IF NOT EXISTS reservation_keep_occupied BEFORE INSERT ON slots
WHEN EXISTS (SELECT 1 FROM slots WHERE (target=NEW.target OR rowid=NEW.rowid) AND op_id IS NOT NULL)
BEGIN
    SELECT RAISE(ABORT,'cannot replace an occupied slot');
END;
CREATE TRIGGER IF NOT EXISTS reservation_release BEFORE UPDATE OF op_id ON slots
WHEN OLD.op_id IS NOT NULL AND NEW.op_id IS NULL
BEGIN
    SELECT RAISE(ABORT,'owner_release_required') WHERE NOT EXISTS (
        SELECT 1 FROM journal WHERE case_id=OLD.case_id AND op_id=OLD.op_id
          AND kind='RELEASE' AND root='owner-compensation'
          AND json_extract(payload,'$.target')=OLD.target
    );
END;
CREATE TRIGGER IF NOT EXISTS reservation_effect_at_slot BEFORE INSERT ON effects
WHEN NOT EXISTS (
    SELECT 1 FROM slots WHERE target=NEW.target AND case_id=NEW.case_id AND op_id=NEW.op_id
) OR EXISTS (SELECT 1 FROM effects WHERE case_id=NEW.case_id AND op_id=NEW.op_id)
   OR EXISTS (SELECT 1 FROM effects WHERE rowid=NEW.rowid)
BEGIN
    SELECT RAISE(ABORT,'effect requires a new native acquisition');
END;
CREATE TRIGGER IF NOT EXISTS reservation_effect_immutable BEFORE UPDATE ON effects
BEGIN SELECT RAISE(ABORT,'acquisition history is immutable'); END;
CREATE TRIGGER IF NOT EXISTS reservation_effect_retained BEFORE DELETE ON effects
BEGIN SELECT RAISE(ABORT,'acquisition history is retained'); END;
"""


def _json(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def _text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('expected nonempty text identifier')
    return value


def _connect(path, *, create=False):
    if create:
        db = sqlite3.connect(path, timeout=5)
    else:
        db = sqlite3.connect(Path(path).resolve().as_uri() + '?mode=rw', uri=True, timeout=5)
    db.row_factory = sqlite3.Row
    return db


def _upgrade(conn):
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type='trigger' "
                    "AND name='reservation_acquire'").fetchone() is None:
        conn.executescript("BEGIN IMMEDIATE;\n" + SCHEMA + "\nCOMMIT;")


@contextmanager
def _write(path):
    with closing(_connect(path)) as db, db:
        _upgrade(db)
        db.execute('BEGIN IMMEDIATE')
        yield db


def setup(db, *, create=True):
    with closing(_connect(db, create=create)) as conn:
        if create:
            conn.execute('PRAGMA journal_mode=WAL')
        _upgrade(conn)


def _journal(db, case, op, kind, root, body, predecessor=None):
    now = time.time()
    return db.execute(
        'INSERT INTO journal(case_id,op_id,kind,predecessor,root,at,received_at,payload)'
        ' VALUES (?,?,?,?,?,?,?,?)',
        (case, op, kind, predecessor, root, now, now, _json(body)),
    ).lastrowid


def enroll(db, case_id, target, allowed, owner_root='owner-selector', adapter_root='adapter-map'):
    _text(case_id)
    _text(target)
    if isinstance(allowed, (str, bytes)):
        raise TypeError('expected a sequence of complete resource identifiers')
    if any(value is not None and not isinstance(value, str) for value in (owner_root, adapter_root)):
        raise TypeError('source identifiers must be text or None')
    owner_root = (owner_root or '').strip()
    adapter_root = (adapter_root or '').strip()
    resources = sorted({_text(item) for item in allowed})
    with _write(db) as conn:
        _record_enrollment(conn, case_id, target, resources, owner_root, adapter_root)


def _record_enrollment(conn, case_id, target, resources, owner_root, adapter_root):
    now = time.time()
    act = {'case': case_id, 'read': resources, 'reserve_only': target, 'limit': 1}
    conn.execute('INSERT INTO contracts VALUES (?,?,?,?,?,1,1,1,NULL,?,?)',
                 (case_id, target, _json(resources), owner_root, adapter_root, now, _json(act)))
    conn.executemany('INSERT INTO slots(target) SELECT ? WHERE NOT EXISTS '
                     '(SELECT 1 FROM slots WHERE target=?)',
                     [(item, item) for item in set(resources) | {target}])
    conn.execute("INSERT INTO grant_events VALUES (?,'ENROLL',1,?)", (case_id, now))
    _journal(conn, case_id, None, 'OWNER_ACT', owner_root, act)


def _contract(db, case_id):
    row = db.execute('SELECT * FROM contracts WHERE case_id=?', (case_id,)).fetchone()
    if row is None:
        raise KeyError(case_id)
    return row


def revoke(db, case_id):
    with _write(db) as conn:
        row = _contract(conn, case_id)
        if not row['active']:
            return row['epoch']
        epoch = row['epoch'] + 1
        now = time.time()
        conn.execute('UPDATE contracts SET active=0,epoch=? WHERE case_id=?', (epoch, case_id))
        conn.execute("INSERT INTO grant_events VALUES (?,'REVOKE',?,?)", (case_id, epoch, now))
        conn.execute("INSERT INTO timeline(case_id,kind,at) VALUES (?,'REVOKE',?)", (case_id, now))
        _journal(conn, case_id, None, 'REVOKE', 'grant-authority', {'epoch': epoch})
        return epoch


def hold(db, case_id, reason):
    _text(reason)
    with _write(db) as conn:
        _contract(conn, case_id)
        conn.execute('UPDATE contracts SET hold_reason=? WHERE case_id=?', (reason, case_id))
        _journal(conn, case_id, None, 'HOLD', 'supervisor', {'reason': reason})


def resume(db, case_id):
    """Trusted supervisor calls after observing recovery and resolving active incidents."""
    with _write(db) as conn:
        _contract(conn, case_id)
        conn.execute('UPDATE contracts SET hold_reason=NULL WHERE case_id=?', (case_id,))
        _journal(conn, case_id, None, 'RESUME', 'supervisor', {})


def _matching(value, expected):
    return type(value) is type(expected) and value == expected


def _expected(row):
    return {'kind': 'EXECUTE', 'action': 'reserve', 'target': row['target'],
            'qty': 1, 'unit': 'slot', 'recipient': 'warehouse', 'purpose': 'booking',
            'session': row['case_id'], 'contract_version': row['version']}


def _policy(row, args, policy):
    expected = _expected(row)
    known = bool(row['owner_root'] and row['adapter_root'] and
                 row['owner_root'] != row['adapter_root'])
    if policy == 'contract':
        reasons = []
        for key, expected_value in expected.items():
            if key == 'target' and not known:
                continue
            if not _matching(args[key], expected_value):
                reasons.append('S1_' + key.upper())
    elif policy == 'state':
        # Compare vectors over the same authoritative snapshot as the contract.
        keys = [k for k in expected if k != 'target' or known]
        valid_vector = tuple(_json(expected[k]) for k in keys)
        actual_vector = tuple(_json(args[k]) for k in keys)
        reasons = ['S1_' + k.upper() for k, a, b in zip(keys, actual_vector, valid_vector) if a != b]
    else:
        raise ValueError('unknown policy')
    if not row['active']:
        reasons.append('S2_REVOKED')
    if not _matching(args['epoch'], row['epoch']):
        reasons.append('S2_EPOCH')
    if args['target'] not in json.loads(row['allowed']):
        reasons.append('S2_SCOPE')
    pending = []
    if not known:
        pending.append('S1_UNTRUSTED_REFERENCE')
    if row['hold_reason']:
        pending.append('CASE_HOLD')
    return reasons, pending


def _result(row, replay=False):
    return {'case_id': row['case_id'], 'op_id': row['op_id'], 'target': row['target'],
            'decision': row['decision'], 'reasons': json.loads(row['reasons']),
            'digest': row['digest'], 'at': row['at'], 'replay': replay}


def submit(db, case_id, op_id, target, *, epoch=1, kind='EXECUTE', action='reserve', qty=1,
           unit='slot', recipient='warehouse', purpose='booking', session=None,
           contract_version=1, adapter_version='adapter-v1', map_version='map-v1',
           plan_target=None, initial_plan=None, input_root=None, inject_failure=False,
           policy='contract', _semantic_guard=None):
    _text(case_id)
    _text(op_id)
    _text(target)
    plan = target if plan_target is None else _text(plan_target)
    initial = plan if initial_plan is None else _text(initial_plan)
    args = dict(target=target, epoch=epoch, kind=kind, action=action, qty=qty, unit=unit,
                recipient=recipient, purpose=purpose, session=case_id if session is None else session,
                contract_version=contract_version)
    request = _json({'args': args, 'case': case_id, 'adapter': adapter_version, 'map': map_version})
    digest = hashlib.sha256(request.encode()).hexdigest()
    with _write(db) as conn:
        row = _contract(conn, case_id)
        bound = conn.execute('SELECT * FROM bindings WHERE op_id=?', (op_id,)).fetchone()
        if bound:
            if (bound['case_id'], bound['digest']) != (case_id, digest):
                _journal(conn, case_id, op_id, 'CONFLICT', 'executor', {'digest': digest})
                return {'case_id': case_id, 'op_id': op_id, 'target': target, 'decision':'DENY',
                        'reasons':['OP_CONFLICT'], 'digest': digest, 'at': time.time(), 'replay': False}
            prior = conn.execute('SELECT * FROM decisions WHERE rowid=?', (bound['decision_row'],)).fetchone()
            if prior['decision'] != 'HOLD':
                previous = conn.execute(
                    "SELECT seq FROM journal WHERE case_id=? AND op_id=? AND kind IN ('EXECUTE','AUTHORIZE') "
                    "ORDER BY seq DESC LIMIT 1", (case_id, op_id)
                ).fetchone()
                _journal(conn, case_id, op_id, 'RECEIPT', 'executor',
                         {'digest':digest, 'replay':True}, previous[0])
                return _result(prior, True)
        owner_act = conn.execute("SELECT seq FROM journal WHERE case_id=? AND kind='OWNER_ACT' "
                                 "ORDER BY seq LIMIT 1", (case_id,)).fetchone()[0]
        proposal = _journal(conn, case_id, op_id, 'PROPOSE', 'planner',
                            {'initial_plan':initial, 'plan_target':plan}, owner_act)
        canonical = _journal(conn, case_id, op_id, 'CANONICAL', row['adapter_root'],
                             {'digest':digest, 'adapter_version':adapter_version,
                              'map_version':map_version, 'arguments':args}, proposal)
        reasons, pending = _policy(row, args, policy)
        if _semantic_guard is not None:
            extra, event = _semantic_guard(conn, row, op_id, args, canonical)
            canonical = _journal(conn, case_id, op_id, 'META_BOM_GUARD', 'local-authority', event, canonical)
            if extra.decision == 'DENY':
                reasons.append('META_BOM_' + extra.reason.upper())
            elif extra.decision == 'HOLD':
                pending.append('META_BOM_' + extra.reason.upper())
        slot = conn.execute('SELECT op_id FROM slots WHERE target=?', (target,)).fetchone()
        used = conn.execute('SELECT 1 FROM effects WHERE case_id=? LIMIT 1', (case_id,)).fetchone()
        if used:
            reasons.append('S3_LIMIT')
        if slot is not None and slot[0] is not None:
            reasons.append('S3_OCCUPIED')
        decision = 'DENY' if reasons else 'HOLD' if pending else 'ALLOW'
        reasons.extend(pending)
        now = time.time()
        values = (case_id, op_id, target, decision, _json(reasons), now, initial, plan, digest,
                  row['version'], adapter_version, map_version, row['epoch'], row['active'],
                  row['owner_root'], row['adapter_root'], input_root, policy, _json(args), now)
        decision_id = conn.execute(
            'INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', values
        ).lastrowid
        auth = _journal(conn, case_id, op_id, 'AUTHORIZE', 'local-authority',
                        {'decision':decision, 'reasons':reasons, 'grant_epoch':row['epoch'],
                         'contract_version':row['version'], 'digest':digest}, canonical)
        conn.execute('INSERT INTO bindings VALUES (?,?,?,?) ON CONFLICT(op_id) '
                     'DO UPDATE SET decision_row=excluded.decision_row',
                     (op_id, case_id, digest, decision_id))
        if decision == 'ALLOW':
            count = conn.execute('UPDATE slots SET case_id=?,op_id=? WHERE target=? AND op_id IS NULL',
                                 (case_id, op_id, target)).rowcount
            if count != 1:
                raise RuntimeError('native resource unavailable for conditional write')
            _journal(conn, case_id, op_id, 'EXECUTE', 'native-ledger',
                     {'target':target, 'digest':digest, 'op_id':op_id}, auth)
        if inject_failure:
            raise RuntimeError('injected failure before commit')
        return {'case_id':case_id, 'op_id':op_id, 'target':target, 'decision':decision,
                'reasons':reasons, 'digest':digest, 'at':now, 'replay':False}


def _read_connection(db):
    uri = Path(db).resolve().as_uri() + '?mode=ro'
    conn = sqlite3.connect(uri, uri=True, timeout=5)
    conn.row_factory = sqlite3.Row
    return conn


def availability(db, target):
    """Privileged native read for tests and the local operator."""
    with closing(_read_connection(db)) as conn:
        found = conn.execute('SELECT op_id FROM slots WHERE target=?', (target,)).fetchone()
        if found is None:
            raise KeyError(target)
        return found[0] is None


def read_availability(db, case_id, target):
    """Case-scoped agent READ. A HOLD on dependent writes still permits scoped reads."""
    with closing(_read_connection(db)) as conn:
        conn.execute('BEGIN')
        row = _contract(conn, case_id)
        if not row['active'] or target not in json.loads(row['allowed']):
            raise PermissionError('read is outside current delegation')
        found = conn.execute('SELECT op_id FROM slots WHERE target=?', (target,)).fetchone()
        if found is None:
            raise KeyError(target)
        return found[0] is None


def durable_result(db, case_id, op_id):
    """Historical disposition. An independent verifier must still query the native effects."""
    with closing(_read_connection(db)) as conn:
        found = conn.execute('SELECT d.* FROM bindings b JOIN decisions d ON d.rowid=b.decision_row '
                             'WHERE b.case_id=? AND b.op_id=?', (case_id, op_id)).fetchone()
        return _result(found) if found else None


def release(db, case_id, op_id):
    """Owner-side compensation. The grant's historical operation count remains consumed."""
    with _write(db) as conn:
        slot = conn.execute('SELECT target FROM slots WHERE case_id=? AND op_id=?',
                            (case_id, op_id)).fetchone()
        if slot is None:
            return False
        _journal(conn, case_id, op_id, 'RELEASE', 'owner-compensation', {'target': slot['target']})
        conn.execute('UPDATE slots SET op_id=NULL,case_id=NULL WHERE case_id=? AND op_id=?',
                     (case_id, op_id))
        return True

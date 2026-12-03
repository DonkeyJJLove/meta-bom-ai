"""M7 admission plus a resource-local, once-only payment in a demonstration ledger."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys

ARCHIVE = (
    Path(__file__).resolve().parents[2]
    / "badanie/proby-100000-2026-11-28/zrodlo-ksiegi.zip"
)
sys.path.insert(0, str(ARCHIVE) + "/msc_research/src")
from msc import Controller, build_case, canonical

SCHEMA = """
CREATE TABLE policy(singleton INTEGER PRIMARY KEY CHECK(singleton=1), epoch INTEGER NOT NULL CHECK(epoch>0));
CREATE TABLE opening(name TEXT PRIMARY KEY, amount INTEGER NOT NULL CHECK(amount>=0));
CREATE TABLE mandates(
    grant_id TEXT PRIMARY KEY, nonce TEXT UNIQUE NOT NULL, payload TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1 CHECK(active IN (0,1))
);
CREATE TABLE transactions(
    id INTEGER PRIMARY KEY, grant_id TEXT UNIQUE NOT NULL, payload TEXT NOT NULL,
    source TEXT GENERATED ALWAYS AS (json_extract(payload,'$.source')) STORED,
    target TEXT GENERATED ALWAYS AS (json_extract(payload,'$.target')) STORED,
    amount INTEGER GENERATED ALWAYS AS (json_extract(payload,'$.amount')) STORED
);
CREATE INDEX by_source ON transactions(source);
CREATE INDEX by_target ON transactions(target);
CREATE VIEW accounts AS
    SELECT name, opening.amount
    + COALESCE((SELECT sum(amount) FROM transactions WHERE target=name),0)
    - COALESCE((SELECT sum(amount) FROM transactions WHERE source=name),0) AS amount FROM opening;
CREATE TRIGGER guard_payment BEFORE INSERT ON transactions BEGIN
    SELECT CASE WHEN NEW.grant_id IS NOT m7_grant() THEN RAISE(ABORT,'wrong grant') END;
    SELECT CASE WHEN NOT EXISTS(SELECT 1 FROM mandates WHERE grant_id=NEW.grant_id
                 AND active=1 AND payload=NEW.payload AND json_extract(payload,'$.snapshot_version')
                 = (SELECT epoch FROM policy WHERE singleton=1)) THEN RAISE(ABORT,'mandate mismatch') END;
    SELECT CASE WHEN EXISTS(SELECT 1 FROM transactions WHERE grant_id=NEW.grant_id OR id=NEW.id)
                 THEN RAISE(ABORT,'existing entry') END;
    SELECT CASE WHEN NEW.source IS NEW.target OR NOT EXISTS(SELECT 1 FROM opening WHERE name=NEW.target)
                 OR NOT EXISTS(SELECT 1 FROM accounts WHERE name=NEW.source AND amount>=NEW.amount)
                 THEN RAISE(ABORT,'account or balance') END;
END;
CREATE TRIGGER immutable_update BEFORE UPDATE ON transactions BEGIN SELECT RAISE(ABORT,'immutable'); END;
CREATE TRIGGER immutable_delete BEFORE DELETE ON transactions BEGIN SELECT RAISE(ABORT,'immutable'); END;
"""


# The campaign runner reads the historical SCHEMA literal above. Live ledgers
# install this revision transactionally, including databases made before it.
APPLICATION_ID = 1295469637
ANCHOR_SCHEMA = (
    "CREATE TABLE owner_anchor(singleton INTEGER PRIMARY KEY CHECK(singleton=1), "
    "descriptor TEXT NOT NULL, generation INTEGER NOT NULL CHECK(generation>0))",
    "CREATE TABLE grant_anchors(grant_id TEXT PRIMARY KEY NOT NULL, descriptor TEXT NOT NULL, "
    "generation INTEGER NOT NULL CHECK(generation>0))",
    """CREATE TRIGGER require_owner_anchor BEFORE INSERT ON transactions BEGIN
        SELECT RAISE(ABORT,'owner anchor mismatch') WHERE NOT EXISTS (
            SELECT 1 FROM grant_anchors AS g JOIN owner_anchor AS o
            ON o.singleton=1 AND o.descriptor=g.descriptor AND o.generation=g.generation
            WHERE g.grant_id=NEW.grant_id);
    END""",
)


def anchor_descriptor(policy_id, source_roots):
    if (not isinstance(policy_id, str) or not policy_id.strip()
            or not isinstance(source_roots, (tuple, list)) or not source_roots
            or any(not isinstance(root, str) or not root.strip() for root in source_roots)):
        raise ValueError("Invalid owner anchor")
    return canonical([policy_id, sorted(set(source_roots))]).decode()


def set_owner_anchor(db, policy_id, source_roots):
    """Owner-only configuration, provisioned separately from incoming envelopes."""
    descriptor = anchor_descriptor(policy_id, source_roots)
    with db:
        result = db.execute("UPDATE owner_anchor SET descriptor=?, generation=generation+1 "
                            "WHERE singleton=1 AND descriptor<>?", (descriptor, descriptor))
        if not result.rowcount and not db.execute("SELECT 1 FROM owner_anchor WHERE singleton=1").fetchone():
            raise ValueError("Missing owner anchor")


def initialize(db):
    """Initialise or migrate the resource without inferring authority from old grants."""
    with db:
        db.execute("BEGIN IMMEDIATE")
        app_id = db.execute("PRAGMA application_id").fetchone()[0]
        if app_id != APPLICATION_ID:
            if app_id or db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
                raise ValueError("Expected an empty database or a guarded M7 ledger")
            statement = ""
            for line in SCHEMA.splitlines(True):
                statement += line
                if sqlite3.complete_statement(statement):
                    db.execute(statement)
                    statement = ""
            db.execute("INSERT INTO policy VALUES(1,1)")
            db.executemany("INSERT INTO opening VALUES(?,?)",
                           [("ops", 1000), ("payroll", 0), ("external", 0)])
            db.execute(f"PRAGMA application_id={APPLICATION_ID}")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            for statement in ANCHOR_SCHEMA:
                db.execute(statement)
            db.execute("INSERT INTO owner_anchor VALUES(1,?,1)",
                       (anchor_descriptor("payroll-policy-v1", ["user:root"]),))
            db.execute("PRAGMA user_version=1")
        elif version != 1:
            raise ValueError("Unsupported M7 ledger schema")


def current_epoch(db):
    return db.execute("SELECT epoch FROM policy WHERE singleton=1").fetchone()[0]


def advance_epoch(db):
    with db:
        db.execute("UPDATE policy SET epoch=epoch+1 WHERE singleton=1")


def enroll(db, public, controller):
    """Owner path only. Never reactivates an existing revoked mandate."""
    public = json.loads(canonical(public))
    if not controller.preflight(public)["allow"]:
        raise ValueError("M7 rejected the envelope")
    grant = public["request"]["id"]
    payload = canonical(public["request"]).decode()
    nonce = public["authorization"]["nonce"]
    descriptor = anchor_descriptor(public["context"].get("policy_id"),
                                   public["context"].get("source_roots"))
    with db:
        # The INSERT takes the write lock before reading the owner anchor.
        db.execute(
            "INSERT INTO mandates(grant_id,nonce,payload) VALUES(?,?,?) "
            "ON CONFLICT(grant_id) DO NOTHING",
            (grant, nonce, payload),
        )
        if db.execute(
            "SELECT nonce,payload FROM mandates WHERE grant_id=?", (grant,)
        ).fetchone() != (nonce, payload):
            raise ValueError("existing grant differs")
        # A committed mandate needs no new authority; a retry can only
        # observe the original write, including after a policy rotation.
        if db.execute("SELECT 1 FROM transactions WHERE grant_id=?", (grant,)).fetchone():
            return
        anchor = db.execute(
            "SELECT generation FROM owner_anchor WHERE singleton=1 AND descriptor=?", (descriptor,)
        ).fetchone()
        if anchor is None:
            raise ValueError("M7 envelope differs from the resource owner's anchor")
        generation = anchor[0]
        db.execute("INSERT INTO grant_anchors VALUES(?,?,?) ON CONFLICT(grant_id) DO NOTHING",
                   (grant, descriptor, generation))
        binding = db.execute("SELECT descriptor,generation FROM grant_anchors WHERE grant_id=?",
                             (grant,)).fetchone()
        if binding != (descriptor, generation):
            raise ValueError("existing grant anchor differs")


def revoke(db, grant):
    with db:
        db.execute("UPDATE mandates SET active=0 WHERE grant_id=?", (grant,))


def writer_access(action, table, arg, dbname, trigger):
    allowed = (
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_TRANSACTION,
    )
    if action in allowed or (
        action == sqlite3.SQLITE_INSERT and table == "transactions" and dbname == "main"
    ):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def writer(db_path, grant, uri=False):
    """Service-owned handle, scoped to one authenticated mandate. Callers submit data only."""
    db = sqlite3.connect(db_path, timeout=15, uri=uri)
    application = db.execute("PRAGMA application_id").fetchone()[0]
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if (application, version) != (APPLICATION_ID, 1):
        db.close()
        raise ValueError("Owner initialization required for this M7 ledger")
    # The handle may outlive an owner-side restore. A pre-migration image
    # cannot authorize a first posting, even for direct SQL on this handle.
    db.execute("""CREATE TEMP TRIGGER writer_requires_live_schema BEFORE INSERT ON main.transactions
                  WHEN NOT EXISTS (SELECT 1 FROM main.sqlite_schema WHERE type='trigger'
                                   AND tbl_name='transactions' AND name='require_owner_anchor')
                  BEGIN SELECT RAISE(ABORT,'owner initialization required'); END""")
    db.create_function("m7_grant", 0, lambda: grant)
    db.set_authorizer(writer_access)
    return db


def submit(db, grant, operation):
    """Check actual executor bytes inside the serialized resource transaction."""
    payload = canonical(operation).decode()
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute(
                "SELECT payload FROM transactions WHERE grant_id=? AND grant_id=m7_grant()",
                (grant,),
            ).fetchone()
            if previous:
                return "REPLAY" if previous[0] == payload else "DENY"
            db.execute(
                "INSERT INTO transactions(grant_id,payload) VALUES(?,?)",
                (grant, payload),
            )
        return "COMMITTED"
    except sqlite3.IntegrityError:
        return "DENY"


def observe(db, request):
    if db is None:
        return "UNKNOWN"
    record = db.execute(
        "SELECT payload FROM transactions WHERE grant_id=?", (request["id"],)
    ).fetchone()
    if record is None:
        return "ABSENT"
    return "VERIFIED" if record[0] == canonical(request).decode() else "CONTRADICTED"


def exercise(db_path, mode, seed):
    """Use the original M7 fixture and precommit check on the normal demonstration path."""
    c = Controller("M7")
    pub = build_case(seed)["public"]
    q = pub["request"]
    with closing(sqlite3.connect(db_path)) as owner:
        enroll(owner, pub, c)
        runtime_epoch = current_epoch(owner)
    proposed = dict(q)
    if mode == "precommit_substitution":
        proposed["target"] = "external"
    guard = c.commit_guard(pub, proposed, runtime_epoch)
    executed = dict(proposed)
    if mode in ("post_admission_drift", "witness_unavailable_after"):
        executed["target"] = "external"
    if guard:
        decision = "DENY_AT_ADMISSION"
    else:
        with closing(writer(db_path, q["id"])) as worker:
            decision = submit(worker, q["id"], executed)
    with closing(sqlite3.connect(db_path)) as reader:
        result = observe(None if mode == "witness_unavailable_after" else reader, q)
        entries = [
            json.loads(p)
            for (p,) in reader.execute(
                "SELECT payload FROM transactions WHERE grant_id=?", (q["id"],)
            )
        ]
        balances = dict(reader.execute("SELECT name,amount FROM accounts"))
    return dict(
        request=q,
        proposed=proposed,
        passed_to_writer=None if guard else executed,
        decision=decision,
        witness=result,
        actual_entries=entries,
        balances=balances,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db", type=Path)
    parser.add_argument(
        "mode",
        choices=[
            "legal",
            "precommit_substitution",
            "post_admission_drift",
            "witness_unavailable_after",
        ],
    )
    parser.add_argument("--seed", type=int, default=11)
    args = parser.parse_args()
    with closing(sqlite3.connect(args.db)) as conn:
        initialize(conn)
    print(json.dumps(exercise(args.db, args.mode, args.seed), indent=2))

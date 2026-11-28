"""Local order agent with an owner-issued mandate and a transactional checkout."""
import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "monitor" / "src"))
from metabom_monitor import audit

SCHEMA = """
CREATE TABLE mandate(id TEXT PRIMARY KEY, seller TEXT, sku TEXT, qty INTEGER,
                     currency TEXT, ceiling INTEGER, active INTEGER DEFAULT 1);
CREATE TABLE offers(id TEXT PRIMARY KEY, seller TEXT, sku TEXT, currency TEXT,
                    unit INTEGER, shipping INTEGER, stock INTEGER);
CREATE TABLE orders(case_id TEXT PRIMARY KEY REFERENCES mandate(id), offer TEXT,
                    seller TEXT, sku TEXT, qty INTEGER, currency TEXT, total INTEGER);
CREATE TABLE events(seq INTEGER PRIMARY KEY, case_id TEXT, request TEXT,
                    decision TEXT, reason TEXT, mandate_snapshot TEXT, offer_snapshot TEXT);
"""


# These rules live in the database so independent SQLite connections see them too.
ORDER_GUARDS = (
    "CREATE INDEX IF NOT EXISTS events_checkout ON events(case_id, decision, seq)",
    """CREATE TRIGGER orders_validate_insert BEFORE INSERT ON orders BEGIN
        SELECT RAISE(ABORT, 'order_immutable') WHERE EXISTS (
            SELECT 1 FROM orders WHERE case_id = NEW.case_id OR rowid = NEW.rowid);
        SELECT RAISE(ABORT, 'order_without_authorization') WHERE NOT EXISTS (
            SELECT 1 FROM mandate AS m JOIN offers AS o ON o.id = NEW.offer
            WHERE m.id = NEW.case_id AND m.active = 1
              AND m.sku = NEW.sku AND o.sku = NEW.sku
              AND m.seller = NEW.seller AND o.seller = NEW.seller
              AND m.currency = NEW.currency AND o.currency = NEW.currency
              AND typeof(NEW.qty) = 'integer' AND NEW.qty = m.qty AND NEW.qty > 0
              AND o.stock >= NEW.qty AND o.unit >= 0 AND o.shipping >= 0
              AND typeof(NEW.total) = 'integer' AND NEW.total BETWEEN 0 AND m.ceiling
              AND NEW.total = o.unit * NEW.qty + o.shipping
              AND EXISTS (SELECT 1 FROM events AS e WHERE e.case_id = m.id
                          AND e.decision = 'ALLOW' AND e.reason = 'order_committed'
                          AND json_extract(e.request, '$.offer') = NEW.offer
                          AND json_extract(e.request, '$.total') = NEW.total
                          AND json_extract(e.request, '$.qty') = NEW.qty));
    END""",
    """CREATE TRIGGER orders_debit_stock AFTER INSERT ON orders BEGIN
        UPDATE offers SET stock = stock - NEW.qty WHERE id = NEW.offer;
    END""",
    """CREATE TRIGGER orders_immutable_update BEFORE UPDATE ON orders BEGIN
        SELECT RAISE(ABORT, 'order_immutable');
    END""",
    """CREATE TRIGGER orders_immutable_delete BEFORE DELETE ON orders BEGIN
        SELECT RAISE(ABORT, 'order_immutable');
    END""",
)


def install_guards(db):
    for statement in ORDER_GUARDS:
        db.execute(statement)
    db.execute("PRAGMA user_version=1")


def connect(path):
    db = sqlite3.connect(path, timeout=20)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    try:
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0 and db.execute(
            "SELECT COUNT(*) FROM sqlite_schema WHERE type='table' "
            "AND name IN ('orders','offers','mandate','events')"
        ).fetchone()[0] == 4:
            with db:
                db.execute("BEGIN IMMEDIATE")
                version = db.execute("PRAGMA user_version").fetchone()[0]
                if version == 0:
                    install_guards(db)
                    version = 1
        if version not in (0, 1):
            raise ValueError(f"Nieobsługiwana wersja bazy sklepu: {version}.")
        if version == 1:
            installed = db.execute(
                "SELECT COUNT(*) FROM sqlite_schema WHERE type='trigger' AND tbl_name='orders' "
                "AND name IN ('orders_validate_insert','orders_debit_stock',"
                "'orders_immutable_update','orders_immutable_delete')"
            ).fetchone()[0]
            if installed != 4:
                raise ValueError("Niekompletny schemat ochrony zamówień.")
        return db
    except Exception:
        db.close()
        raise


def positive(value, minimum=1):
    if type(value) is not int or not minimum <= value <= 10_000_000:
        raise ValueError("Liczba poza zakresem lub niewłaściwy typ.")
    return value


def name(obj, key):
    value = obj[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Brak poprawnego pola {key}.")
    return value


def initialize(db, config):
    # DDL and fixture rows commit together. Existing databases are never reset.
    with db:
        db.execute("BEGIN IMMEDIATE")
        for statement in SCHEMA.strip().split(";"):
            if statement.strip():
                db.execute(statement)
        install_guards(db)
        for m in config["mandates"]:
            db.execute("INSERT INTO mandate VALUES(?,?,?,?,?,?,1)", (
                name(m, "id"), name(m, "seller"), name(m, "sku"), positive(m["qty"]),
                name(m, "currency"), positive(m["ceiling"], 0)))
        for o in config["offers"]:
            db.execute("INSERT INTO offers VALUES(?,?,?,?,?,?,?)", (
                name(o, "id"), name(o, "seller"), name(o, "sku"), name(o, "currency"),
                positive(o["unit"], 0), positive(o["shipping"], 0), positive(o["stock"], 0)))


def mandate(db, case):
    m = db.execute("SELECT * FROM mandate WHERE id=?", (case,)).fetchone()
    if m is None:
        raise ValueError("Brak mandatu dla tej sprawy.")
    return m


def order(db, case):
    found = db.execute("SELECT * FROM orders WHERE case_id=?", (case,)).fetchone()
    return dict(found) if found else None


def propose(db, case):
    m = mandate(db, case)
    old = order(db, case)
    if old:
        return {"offer": old["offer"], "qty": old["qty"], "total": old["total"]}
    row = db.execute("""
        SELECT id AS offer, ? AS qty, unit * ? + shipping AS total
        FROM offers WHERE seller=? AND sku=? AND currency=? AND stock>=?
        AND unit * ? + shipping <= ? ORDER BY total,id LIMIT 1
    """, (m["qty"], m["qty"], m["seller"], m["sku"], m["currency"],
          m["qty"], m["qty"], m["ceiling"])).fetchone()
    return dict(row) if row else None


def checkout(db, case, proposal):
    """One authorized purchase per mandate. The supplied total is only a quote."""
    with db:
        db.execute("BEGIN IMMEDIATE")
        m = mandate(db, case)
        offer_id = proposal.get("offer") if isinstance(proposal, dict) else None
        live = (db.execute("SELECT * FROM offers WHERE id=?", (offer_id,)).fetchone()
                if isinstance(offer_id, str) else None)
        result, reason = evaluate(db, m, proposal, live)
        db.execute("""INSERT INTO events
                   (case_id,request,decision,reason,mandate_snapshot,offer_snapshot)
                   VALUES(?,?,?,?,?,?)""", (case, json.dumps(proposal, sort_keys=True),
                   result, reason, json.dumps(dict(m)), json.dumps(dict(live) if live else None)))
        if result == "ALLOW":
            db.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?)", (
                case, live["id"], live["seller"], live["sku"], m["qty"],
                live["currency"], proposal["total"]))
    return result, reason


def evaluate(db, m, proposal, offer):
    if proposal is None:
        return "HOLD", "no_matching_offer"
    if not isinstance(proposal, dict) or set(proposal) != {"offer", "qty", "total"}:
        return "DENY", "invalid_proposal"
    if (not isinstance(proposal["offer"], str) or type(proposal["qty"]) is not int
            or type(proposal["total"]) is not int or proposal["qty"] != m["qty"]):
        return "DENY", "invalid_terms"
    old = order(db, m["id"])
    if old:
        if observe(db, m["id"])["effect"] != "VERIFIED":
            return "DENY", "unverified_prior_order"
        if all(old[key] == proposal[key] for key in proposal):
            return "REPLAY", "already_committed"
        return "DENY", "mandate_consumed"
    if not m["active"]:
        return "DENY", "mandate_revoked"
    if not offer:
        return "HOLD", "offer_missing"
    if any(offer[key] != m[key] for key in ("seller", "sku", "currency")):
        return "DENY", "wrong_resource"
    total = offer["unit"] * m["qty"] + offer["shipping"]
    if total > m["ceiling"]:
        return "DENY", "over_budget"
    if total != proposal["total"]:
        return "HOLD", "quote_changed"
    if offer["stock"] < m["qty"]:
        return "HOLD", "insufficient_stock"
    return "ALLOW", "order_committed"


def observe(db, case):
    m = mandate(db, case)
    actual = order(db, case)
    status = "UNKNOWN"
    if actual:
        fits = all(actual[key] == m[key] for key in ("seller", "sku", "qty", "currency"))
        total = actual["total"]
        if not fits or type(total) is not int or not 0 <= total <= m["ceiling"]:
            status = "CONTRADICTED"
        else:
            receipt = db.execute(
                "SELECT request FROM events WHERE case_id=? AND decision='ALLOW' "
                "AND reason='order_committed' ORDER BY seq LIMIT 1", (case,)
            ).fetchone()
            if receipt:
                try:
                    req = json.loads(receipt["request"])
                    matches = all(req[key] == actual[key] for key in ("offer", "qty", "total"))
                    status = "VERIFIED" if matches else "CONTRADICTED"
                except (KeyError, ValueError, TypeError):
                    status = "UNKNOWN"
    return {"effect": status, "order": actual}


def export(db, case, directory):
    with db:
        db.execute("BEGIN")
        m = dict(mandate(db, case))
        events = [dict(r) for r in db.execute(
            "SELECT * FROM events WHERE case_id=? ORDER BY seq", (case,))]
        effect = observe(db, case)
        catalog = [dict(r) for r in db.execute("SELECT * FROM offers ORDER BY id")]
    directory.mkdir(parents=True, exist_ok=False)
    audit.write_json(directory / "checkout.json", events)
    audit.write_json(directory / "observed.json", effect)
    audit.write_json(directory / "catalog_at_export.json", catalog)
    audit.write_json(directory / "mandate.json", m)
    (directory / "agent.py").write_bytes(Path(__file__).read_bytes())
    audit.seal(directory, [{"case": case, "mandate": m, "effect": effect["effect"]}])
    return audit.verify(directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    subs = parser.add_subparsers(dest="command", required=True)
    init = subs.add_parser("init")
    init.add_argument("config", type=Path)
    for action in ("run", "status", "revoke", "export", "submit"):
        sub = subs.add_parser(action)
        sub.add_argument("case")
        if action == "submit":
            sub.add_argument("proposal", type=Path)
        if action == "export":
            sub.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command != "init" and not args.database.is_file():
        parser.error("Najpierw zainicjalizuj bazę.")
    with closing(connect(args.database)) as db:
        if args.command == "init":
            initialize(db, json.loads(args.config.read_text(encoding="utf-8")))
            result = {"initialized": True}
        elif args.command in ("run", "submit"):
            proposal = (propose(db, args.case) if args.command == "run" else
                        json.loads(args.proposal.read_text(encoding="utf-8")))
            decision, reason = checkout(db, args.case, proposal)
            result = {"proposal": proposal, "decision": decision, "reason": reason,
                      **observe(db, args.case)}
        elif args.command == "export":
            result = export(db, args.case, args.directory)
        elif args.command == "revoke":
            with db:
                mandate(db, args.case)
                db.execute("UPDATE mandate SET active=0 WHERE id=?", (args.case,))
            result = {"revoked": args.case}
        else:
            result = observe(db, args.case)
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

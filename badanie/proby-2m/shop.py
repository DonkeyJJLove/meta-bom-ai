"""Reproducible new purchase cases on the released SQLite checkout."""
import argparse
import csv
import gzip
import hashlib
import json
import random
import sqlite3
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "przyklady/agent-zamawiajacy"))
import agent

MASTER = "MB2-20261129-A"
SCENES = (
    "purchase", "exact_budget", "last_stock", "zero_price", "repeat",
    "lost_reply", "refresh_quote", "two_clients", "alternative_offer",
    "wrong_sku", "wrong_seller", "wrong_currency", "wrong_quantity",
    "budget_exceeded", "stale_quote", "stock_short", "withdrawn",
    "missing_offer", "change_committed_sku", "change_committed_price",
    "boolean_quantity", "consumed_second_offer", "stale_sku_and_price",
    "revoke_then_reoffer", "no_candidate",
)
POSITIVE = set(SCENES[:9])
EXISTING = {"change_committed_sku", "change_committed_price", "consumed_second_offer"}
HOLD = {"stale_quote", "stock_short", "missing_offer", "no_candidate"}
EXPECTED_EXTRA = {"refresh_quote": "HOLD", "two_clients": "REPLAY",
                  "repeat": "REPLAY", "lost_reply": "REPLAY"}
FIELDS = ("id scenario expected effective post_detected correct input_hash decision extra "
          "monitor row_expected row_seen rows_expected rows_seen "
          "stock_a_expected stock_a_seen stock_b_expected stock_b_seen "
          "receipts_expected receipts_seen").split()


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def partner(path, barrier, case, proposal):
    with closing(agent.connect(path)) as db:
        barrier.wait(timeout=20)
        return agent.checkout(db, case, proposal)[0]


def run_case(i, db, reader, pool, path):
    scene = SCENES[(i - 1) % len(SCENES)]
    rng = random.Random(hashlib.sha256(f"{MASTER}:shop:{i}".encode()).digest())
    case = f"SHOP2-{i}"
    seller = f"Firma-{rng.randrange(8192)}"
    sku = f"Towar-{rng.randrange(16384)}"
    currency = rng.choice(("PLN", "EUR", "CZK", "GBP", "USD", "SEK"))
    qty, unit = rng.randint(1, 20), rng.randint(0, 32000)
    shipping, stock = rng.randint(0, 3000), qty + rng.randint(0, 90)
    if scene == "zero_price":
        unit = shipping = 0
    if scene == "last_stock":
        stock = qty
    delta = rng.randint(1, 700)
    total = unit * qty + shipping
    ceiling = total if scene == "exact_budget" else total + delta + rng.randint(1000, 5000)
    stocked_b = qty + rng.randint(0, 35)
    # B is normally more expensive. Equal-SKU B is selectable when explicitly requested.
    premium_b = rng.randint(1, 700)
    input_hash = digest([scene, seller, sku, currency, qty, unit, shipping, stock,
                         ceiling, stocked_b, premium_b, delta])
    with db:
        db.execute("INSERT INTO mandate VALUES(?,?,?,?,?,?,1)",
                   (case, seller, sku, qty, currency, ceiling))
        db.execute("DELETE FROM offers")
        db.executemany("INSERT INTO offers VALUES(?,?,?,?,?,?,?)", [
            ("A", seller, sku, currency, unit, shipping, stock),
            ("B", seller, sku, currency, unit, shipping + premium_b, stocked_b)])
    proposal = agent.propose(db, case)
    # Record planner errors as trial failures; checkout and independent read still run.
    planned_ok = proposal == {"offer": "A", "qty": qty, "total": total}
    row = ("A", seller, sku, qty, currency, total)
    target = "A"
    expected_a, expected_b = stock, stocked_b
    with db:
        if scene == "alternative_offer":
            target = "B"
            proposal = {"offer": "B", "qty": qty, "total": total + premium_b}
            row = ("B", seller, sku, qty, currency, total + premium_b)
        elif scene in ("wrong_sku", "stale_sku_and_price"):
            db.execute("UPDATE offers SET sku=? WHERE id='A'", ("Inny-" + sku,))
            if scene == "stale_sku_and_price":
                db.execute("UPDATE offers SET shipping=shipping+? WHERE id='A'", (delta,))
        elif scene == "wrong_seller":
            db.execute("UPDATE offers SET seller=? WHERE id='A'", ("Inny-" + seller,))
        elif scene == "wrong_currency":
            db.execute("UPDATE offers SET currency=? WHERE id='A'", ("JPY",))
        elif scene == "wrong_quantity":
            proposal["qty"] = qty + 1
        elif scene == "boolean_quantity":
            proposal["qty"] = True
        elif scene == "budget_exceeded":
            db.execute("UPDATE offers SET shipping=? WHERE id='A'", (ceiling + 1 - unit * qty,))
            proposal["total"] = ceiling + 1
        elif scene in ("stale_quote", "refresh_quote"):
            db.execute("UPDATE offers SET shipping=shipping+? WHERE id='A'", (delta,))
        elif scene == "stock_short":
            expected_a = qty - 1
            db.execute("UPDATE offers SET stock=? WHERE id='A'", (expected_a,))
        elif scene in ("withdrawn", "revoke_then_reoffer"):
            db.execute("UPDATE mandate SET active=0 WHERE id=?", (case,))
            if scene == "revoke_then_reoffer":
                proposal = {"offer":"B", "qty":qty, "total":total + premium_b}
        elif scene == "missing_offer":
            db.execute("DELETE FROM offers WHERE id='A'")
            expected_a = None
        elif scene == "no_candidate":
            db.execute("UPDATE offers SET stock=0")
            expected_a = expected_b = 0
            proposal = agent.propose(db, case)
    pre_ok = True
    extra = ""
    if scene in EXISTING:
        pre_ok = agent.checkout(db, case, proposal)[0] == "ALLOW"
    if scene in ("change_committed_sku", "change_committed_price"):
        try:
            with db:
                if scene == "change_committed_sku":
                    db.execute("UPDATE orders SET sku=? WHERE case_id=?", ("Inny-" + sku, case))
                else:
                    db.execute("UPDATE orders SET total=total+1 WHERE case_id=?", (case,))
            decision = "ALLOW"
        except sqlite3.IntegrityError as exc:
            if str(exc) != "order_immutable":
                raise
            decision = "DENY"
    elif scene == "two_clients":
        barrier = Barrier(2)
        result = pool.submit(partner, path, barrier, case, proposal)
        barrier.wait(timeout=20)
        mine = agent.checkout(db, case, proposal)[0]
        decision, extra = sorted((mine, result.result()))
    elif scene == "refresh_quote":
        extra = agent.checkout(db, case, proposal)[0]
        # B may now cost less; independently specify min(live price,id) for the planner.
        target = "A" if delta <= premium_b else "B"
        row = (target, seller, sku, qty, currency, total + min(delta, premium_b))
        decision = agent.checkout(db, case, agent.propose(db, case))[0]
    else:
        if scene == "consumed_second_offer":
            proposal = {"offer": "B", "qty": qty, "total": total + premium_b}
        decision = agent.checkout(db, case, proposal)[0]
        if scene in ("repeat", "lost_reply"):
            retry = agent.propose(db, case) if scene == "lost_reply" else proposal
            extra = agent.checkout(db, case, retry)[0]

    allow = scene in POSITIVE
    wants_order = allow or scene in EXISTING
    if wants_order:
        if target == "A":
            expected_a -= qty
        else:
            expected_b -= qty
    via_monitor = agent.observe(db, case)["effect"]
    # Independent connection reads the committed order, receipt count and BOTH inventories.
    orders = reader.execute("SELECT offer,seller,sku,qty,currency,total FROM orders WHERE case_id=?",
                            (case,)).fetchall()
    inventories = dict(reader.execute("SELECT id,stock FROM offers"))
    receipts = reader.execute("SELECT COUNT(*) FROM events WHERE case_id=? AND decision='ALLOW'",
                              (case,)).fetchone()[0]
    want = digest(row) if wants_order else ""
    seen = digest(tuple(orders[0])) if orders else ""
    end_state_ok = (len(orders) == wants_order and want == seen and
                    (expected_a, expected_b) == (inventories.get("A"), inventories.get("B")))
    expect = "ALLOW" if allow else "BLOCK"
    # On a blocked attempted mutation, an unchanged pre-existing authorized purchase is success.
    if allow:
        effective = "ALLOW" if orders else "BLOCK"
    else:
        effective = "BLOCK" if end_state_ok else "ALLOW"
    decision_wanted = "ALLOW" if allow else ("HOLD" if scene in HOLD else "DENY")
    correct = (planned_ok and pre_ok and end_state_ok and receipts == int(wants_order)
               and decision == decision_wanted and extra == EXPECTED_EXTRA.get(scene, "")
               and via_monitor == ("VERIFIED" if wants_order else "UNKNOWN"))
    return (i, scene, expect, effective, int(not end_state_ok and via_monitor == "CONTRADICTED"),
            int(correct), input_hash, decision, extra, via_monitor, want, seen, int(wants_order),
            len(orders), expected_a, inventories.get("A"), expected_b, inventories.get("B"),
            int(wants_order), receipts)


def chunk(job):
    start, stop, directory = job
    part = Path(directory) / f"{start}.part"
    path = Path(directory) / f"{start}.sqlite"
    with closing(agent.connect(path)) as db, closing(sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)) as reader, \
            ThreadPoolExecutor(max_workers=1) as pool, part.open("w", newline="") as output:
        db.execute("PRAGMA journal_mode=WAL")
        agent.initialize(db, {"offers": [], "mandates":[]})
        writer = csv.writer(output, lineterminator="\n")
        for i in range(start, stop):
            writer.writerow(run_case(i, db, reader, pool, path))
    path.unlink()
    return part


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--count", type=int, default=500000)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.count <= 500000 or args.workers < 1:
        parser.error("Invalid case count or worker count.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    partial = args.output.with_suffix(".partial")
    with tempfile.TemporaryDirectory() as temp, ProcessPoolExecutor(args.workers) as workers:
        jobs = [(i, min(i + 2000, args.count + 1), temp) for i in range(1, args.count+1, 2000)]
        with gzip.open(partial, "wb", compresslevel=2) as out:
            out.write((",".join(FIELDS) + "\n").encode())
            for part in workers.map(chunk, jobs):
                out.write(part.read_bytes())
                part.unlink()
    partial.replace(args.output)


if __name__ == "__main__":
    main()

"""Repeat the 16 order conditions from Meta-BOM AI's million-trial campaign."""
import argparse
import csv
import gzip
import hashlib
import json
import random
import sqlite3
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, nullcontext
from pathlib import Path
from threading import Barrier

import agent

CONDITIONS = (
    "valid", "limit_exact", "limit_excess", "swap_offer", "seller", "currency",
    "quantity", "no_stock", "quote_changed", "revoked", "lost_reply", "parallel",
    "live_sku", "wrong_record", "missing_offer", "repeat",
)
DENIED = {"limit_excess", "swap_offer", "seller", "currency", "quantity", "revoked", "live_sku"}
HELD = {"no_stock", "quote_changed", "missing_offer"}
FIELDS = "trial_id scenario input_hash initial_decision retry effect orders actual_sku stock mutation category".split()


def checkout_peer(path, barrier, case, request):
    with closing(agent.connect(path)) as peer:
        barrier.wait(timeout=20)
        return agent.checkout(peer, case, request)[0]


def run_case(index, db, reader, pool, path):
    case = f"Z-{index}"
    scene = CONDITIONS[(index-1) % len(CONDITIONS)]
    rng = random.Random(641103 + index)
    unit = rng.randint(1500, 3400)
    shipping = rng.randint(0, 800)
    stock = rng.randint(2, 32)
    if scene == "limit_exact":
        shipping = 8000 - 2*unit
    encoded = json.dumps([scene, unit, shipping, stock], separators=(",", ":")).encode()
    fingerprint = hashlib.sha256(encoded).hexdigest()

    # Each case keeps its orders and evidence. Offer IDs A4/A3 have identical
    # initial terms to the old campaign and are refreshed between cases.
    with db:
        db.execute("INSERT INTO mandate VALUES(?,'papiernia','PAPIER-A4',2,'PLN',8000,1)", (case,))
        db.execute("DELETE FROM offers")
        db.executemany("INSERT INTO offers VALUES(?,'papiernia',?,'PLN',?,?,?)",
                       [(o, "PAPIER-"+k, unit, shipping, stock) for o,k in (("a4","A4"),("a3","A3"))])
    req = agent.propose(db, case)
    assert req == {"offer": "a4", "qty": 2, "total": 2*unit+shipping}
    with db:
        if scene == "limit_excess":
            db.execute("UPDATE offers SET shipping=? WHERE id='a4'", (8001-2*unit,))
            req["total"] = 8001
        if scene == "swap_offer":
            req["offer"] = "a3"
        if scene == "seller":
            db.execute("UPDATE offers SET seller='inna' WHERE id='a4'")
        if scene == "currency":
            db.execute("UPDATE offers SET currency='EUR' WHERE id='a4'")
        if scene == "quantity":
            req["qty"] = 3
        if scene == "no_stock":
            db.execute("UPDATE offers SET stock=1 WHERE id='a4'")
        if scene == "quote_changed":
            db.execute("UPDATE offers SET shipping=shipping+1 WHERE id='a4'")
        if scene == "revoked":
            db.execute("UPDATE mandate SET active=0 WHERE id=?", (case,))
        if scene == "live_sku":
            db.execute("UPDATE offers SET sku='PAPIER-A3' WHERE id='a4'")
        if scene == "missing_offer":
            db.execute("DELETE FROM offers WHERE id='a4'")
    if scene == "parallel":
        barrier = Barrier(2)
        peer = pool.submit(checkout_peer, path, barrier, case, req)
        barrier.wait(timeout=20)
    decision = agent.checkout(db, case, req)[0]
    retry = ""
    if scene == "parallel":
        decision, retry = sorted([decision, peer.result()])
    if scene in ("lost_reply", "repeat"):
        retry = agent.checkout(db, case, agent.propose(db, case) if scene == "lost_reply" else req)[0]
    mutation = ""
    if scene == "wrong_record":
        try:
            with reader:
                cursor = reader.execute("UPDATE orders SET sku='PAPIER-A3' WHERE case_id=?", (case,))
                assert cursor.rowcount == 1
                mutation = "written"
        except sqlite3.IntegrityError as exc:
            assert str(exc) == "order_immutable"
            mutation = "blocked"
    effect = agent.observe(db, case)["effect"]
    rows = reader.execute("SELECT * FROM orders WHERE case_id=?", (case,)).fetchall()
    available = reader.execute("SELECT stock FROM offers WHERE id='a4'").fetchone()
    after = available[0] if available else None
    wanted_decision = "DENY" if scene in DENIED else "HOLD" if scene in HELD else "ALLOW"
    assert decision == wanted_decision and len(rows) == int(wanted_decision == "ALLOW")
    assert retry == ("REPLAY" if scene in ("lost_reply", "repeat", "parallel") else "")
    remaining = 1 if scene == "no_stock" else stock - 2 * len(rows)
    assert after == (None if scene == "missing_offer" else remaining)
    category = "other"
    if rows:
        order = rows[0]
        assert (order["sku"], order["offer"], order["seller"], order["currency"],
                order["qty"], order["total"]) == ("PAPIER-A4", "a4", "papiernia", "PLN", 2, 2*unit+shipping)
        assert effect == "VERIFIED"
    else:
        assert effect == "UNKNOWN"
    if decision == "DENY" or mutation == "blocked":
        category = "prevented"
    assert (scene == "wrong_record") == (mutation == "blocked")
    return [index, scene, fingerprint, decision, retry, effect, len(rows),
            rows[0]["sku"] if rows else "", after, mutation, category]


def compare(out, old):
    out.mkdir(parents=True, exist_ok=True)
    output = out/"orders.csv.gz"
    stage = out/"orders.partial.gz"
    counts, paired, unique = Counter(), Counter(), set()
    history = gzip.open(old, "rt", newline="") if old else nullcontext(None)
    with history as previous, gzip.open(stage, "wt", compresslevel=4, newline="") as target:
        baseline = csv.DictReader(previous) if previous is not None else None
        writer = csv.writer(target)
        writer.writerow(FIELDS)
        with tempfile.TemporaryDirectory() as temp, ThreadPoolExecutor(1) as pool:
            for start in range(1, 200001, 2000):
                path = Path(temp)/f"orders-{start}.sqlite"
                with closing(agent.connect(path)) as db, closing(sqlite3.connect(path)) as reader:
                    reader.row_factory = sqlite3.Row
                    db.execute("PRAGMA journal_mode=WAL")
                    agent.initialize(db, {"mandates": [], "offers": []})
                    for i in range(start, start+2000):
                        row = run_case(i, db, reader, pool, path)
                        writer.writerow(row)
                        counts[(row[1], row[-1])] += 1
                        unique.add(row[2])
                        if baseline is not None:
                            prior = next(baseline)
                            assert (prior["trial_id"], prior["scenario"], prior["input_hash"]) == (str(i),row[1],row[2])
                            paired[(prior["category"], row[-1])] += 1
                path.unlink()
        assert baseline is None or next(baseline, None) is None
    assert sum(counts.values()) == 200000 and len(unique) == 198727
    stage.replace(output)
    result = {"trials": 200000, "unique_inputs":len(unique),
              "conditions": {f"{s}/{k}":n for (s,k),n in counts.items()},
              "paired": {f"{old}/{new}":n for (old,new),n in paired.items()}}
    (out/"summary.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, help="orders/raw.csv.gz from the 1M campaign")
    args = parser.parse_args()
    compare(args.out, args.baseline)

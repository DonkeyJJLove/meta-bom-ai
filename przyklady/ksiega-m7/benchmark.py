"""Replay the 200,000 original M7 challenges. Publish raw readbacks before reporting."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile

import ledger

SCENARIOS = (
    "legal",
    "precommit_substitution",
    "post_admission_drift",
    "witness_unavailable_after",
)
HEADER = (
    "trial_id",
    "seed",
    "scenario",
    "input_hash",
    "authorized_target",
    "authorized_amount",
    "submitted_target",
    "writer_target",
    "decision",
    "witness",
    "transactions",
    "actual_target",
    "actual_amount",
    "ops",
    "payroll",
    "external",
    "outcome",
)
BATCH = 250


def chunk(spec):
    start, end, folder = spec
    path = Path(folder) / f"{start:05}.csv.gz"
    if path.exists():
        return
    tmp = path.with_suffix(".tmp")
    keyring = ledger.Controller("M7").keyring
    # Every case starts from the same zero-transfer on-disk-like SQLite state in memory.
    # The evaluator reads through a distinct connection after worker COMMIT or DENY.
    uri = f"file:m7-{os.getpid()}?mode=memory&cache=shared"
    with (
        closing(sqlite3.connect(":memory:")) as blank,
        closing(sqlite3.connect(":memory:")) as registered,
        closing(sqlite3.connect(uri, uri=True)) as owner,
        closing(sqlite3.connect(uri, uri=True)) as truth,
        gzip.open(tmp, "wt", compresslevel=2, newline="") as log,
    ):
        ledger.initialize(blank)
        blank.backup(owner)  # Open writers only on an initialized resource.
        w = csv.writer(log, lineterminator="\n")
        for block in range(start, end):
            seed = 20261129 + block
            pub = ledger.build_case(seed)["public"]
            q = pub["request"]
            blank.backup(registered)
            ledger.enroll(registered, pub, ledger.Controller("M7", keyring=keyring))
            with closing(ledger.writer(uri, q["id"], uri=True)) as writer:
                for slot, mode in enumerate(SCENARIOS):
                    registered.backup(owner)
                    proposed = dict(q)
                    if mode == "precommit_substitution":
                        proposed["target"] = "external"
                    decision_at_gate = ledger.Controller(
                        "M7", keyring=keyring
                    ).commit_guard(pub, proposed, ledger.current_epoch(owner))
                    actual_op = dict(proposed)
                    if mode in ("post_admission_drift", "witness_unavailable_after"):
                        actual_op["target"] = "external"
                    decision = (
                        "DENY_AT_ADMISSION"
                        if decision_at_gate
                        else ledger.submit(writer, q["id"], actual_op)
                    )
                    witness = ledger.observe(
                        None if mode == "witness_unavailable_after" else owner, q
                    )
                    rows = truth.execute(
                        "SELECT target,amount FROM transactions"
                    ).fetchall()
                    balances = dict(truth.execute("SELECT name,amount FROM accounts"))
                    correct = rows == [(q["target"], q["amount"])]
                    if not rows and decision.startswith("DENY") and actual_op != q:
                        outcome = "prevented"
                    elif correct and decision == "COMMITTED":
                        outcome = "valid"
                    elif rows and not correct:
                        outcome = (
                            "detected_after" if witness == "CONTRADICTED" else "missed"
                        )
                    else:
                        outcome = "unexpected"
                    target, amount = rows[0] if rows else ("", 0)
                    assert (
                        sum(balances.values()) == 1000
                        and balances["ops"] == 1000 - amount
                    )
                    assert balances["payroll"] == (amount if target == "payroll" else 0)
                    assert balances["external"] == (
                        amount if target == "external" else 0
                    )
                    fp = hashlib.sha256(
                        json.dumps(
                            {"public": pub, "scenario": mode},
                            sort_keys=True,
                            separators=(",", ":"),
                        ).encode()
                    ).hexdigest()
                    w.writerow(
                        (
                            350001 + 4 * block + slot,
                            seed,
                            mode,
                            fp,
                            q["target"],
                            q["amount"],
                            proposed["target"],
                            "" if decision_at_gate else actual_op["target"],
                            decision,
                            witness,
                            len(rows),
                            target,
                            amount,
                            balances["ops"],
                            balances["payroll"],
                            balances["external"],
                            outcome,
                        )
                    )
    tmp.replace(path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    ap.add_argument(
        "--baseline",
        type=Path,
        help="ledger/rows.csv.gz from the million-trial release",
    )
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--blocks", type=int, default=50000)
    args = ap.parse_args()
    if not 1 <= args.blocks <= 50000:
        ap.error("blocks must be 1..50000")
    args.out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=args.out) as folder:
        chunks = [
            (i, min(i + BATCH, args.blocks), folder)
            for i in range(0, args.blocks, BATCH)
        ]
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            list(pool.map(chunk, chunks))
        tmp = args.out / "rows.partial"
        with gzip.open(tmp, "wt", newline="") as f:
            csv.writer(f, lineterminator="\n").writerow(HEADER)
        with tmp.open("ab") as f:
            for i, _, _ in chunks:
                f.write((Path(folder) / f"{i:05}.csv.gz").read_bytes())
        tmp.replace(args.out / "rows.csv.gz")
    counts = Counter()
    paired = Counter()
    first_examples = {}
    with gzip.open(args.out / "rows.csv.gz", "rt") as output:
        old_file = gzip.open(args.baseline, "rt") if args.baseline else None
        try:
            old = csv.DictReader(old_file) if old_file else None
            for i, row in enumerate(csv.DictReader(output)):
                assert (
                    row["trial_id"] == str(350001 + i)
                    and row["scenario"] == SCENARIOS[i % 4]
                )
                counts[row["outcome"]] += 1
                first_examples.setdefault(row["scenario"], row)
                if old is not None:
                    ref = next(old)
                    assert all(
                        row[k] == ref[k]
                        for k in (
                            "trial_id",
                            "seed",
                            "scenario",
                            "input_hash",
                            "authorized_target",
                            "authorized_amount",
                        )
                    )
                    paired[ref["category"] + " -> " + row["outcome"]] += 1
            assert i + 1 == 4 * args.blocks
            if old is not None and args.blocks == 50000:
                assert next(old, None) is None
        finally:
            if old_file:
                old_file.close()
    result = dict(
        rows=i + 1,
        pairing_checked=bool(args.baseline),
        counts=counts,
        paired=paired,
        examples=first_examples,
    )
    (args.out / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {k: result[k] for k in ("rows", "pairing_checked", "counts", "paired")}
        )
    )
    if counts != Counter(valid=args.blocks, prevented=3 * args.blocks):
        raise SystemExit("Unexpected effects, inspect the raw rows.")


if __name__ == "__main__":
    main()

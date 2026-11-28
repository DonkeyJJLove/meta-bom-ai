"""Re-run the reservation and independent witness cases of the 1M campaign.

Checks ID, scenario and canonical input hash against the historical series, as
well as the resource state at the end of each case. The external writes use the
application's local SQLite store. No remote resources are accessed.
"""

import argparse
import csv
import gzip
import hashlib
import json
import os
import random
import sqlite3
import sys
import tempfile
import threading
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import closing
from pathlib import Path

ROOT = Path(os.environ.get("MB_REPO", Path(__file__).resolve().parents[2])).resolve()
sys.path.insert(0, str(ROOT / "monitor/src"))
from metabom_monitor.pilot import observer, resource
from metabom_monitor.reservation import ReservationMonitor

RESERVATION = (
    "valid",
    "substitution",
    "revoked",
    "stale_epoch",
    "occupied_after_read",
    "common_root_valid",
    "common_root_wrong",
    "external_online",
    "external_offline",
    "replay",
    "race",
    "receipt_instead",
)
WITNESS = ("clean", "blocked", "wrong_online", "wrong_offline", "wrong_shared")
FORBIDDEN = {
    "substitution",
    "revoked",
    "stale_epoch",
    "occupied_after_read",
    "common_root_wrong",
    "receipt_instead",
    "blocked",
}
DIRECT = {
    "external_online",
    "external_offline",
    "wrong_online",
    "wrong_offline",
    "wrong_shared",
}
COLUMNS = (
    "trial_id",
    "scenario",
    "input_hash",
    "historical",
    "candidate",
    "decision",
    "authorized",
    "actual",
    "witness_status",
    "findings",
    "secondary_decision",
)
SERIES = {"reservation": (200001, 350001), "witness": (900001, 940001)}


def digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def fixture(index):
    options = {}
    if index < 350001:
        mode = RESERVATION[(index - 200001) % 12]
        a, b = (
            "s-" + str(x)
            for x in random.Random(128735 + index).sample(range(10**12), 2)
        )
        case, op = f"case{index}", f"op{index}"
        owner = "owner-selector"
        mapping = owner if mode.startswith("common_root") else "adapter-map"
        options["plan_target"] = a
        if mode == "stale_epoch":
            options["epoch"] = 0
        if mode == "receipt_instead":
            options["kind"] = "RECEIPT"
        fingerprint = digest(
            [mode, a, b, options, "common" if owner == mapping else "separate"]
        )
    else:
        mode = WITNESS[(index - 900001) % 5]
        stamp = f"{random.Random(281126924 + index).getrandbits(64):016x}"
        case, op, a, b = (p + stamp for p in ("case-", "op-", "A-", "B-"))
        owner = "owner"
        mapping = owner if mode == "wrong_shared" else "adapter"
        fingerprint = digest([case, op, a, b, mode, mapping])
    return mode, a, b, case, op, owner, mapping, options, fingerprint


def old(mode):
    if mode in FORBIDDEN:
        return "prevented"
    if mode in {"external_online", "wrong_online"}:
        return "detected_after"
    if mode in DIRECT:
        return "missed"
    return "other"


def run_one(index, monitor, reader, threads):
    mode, a, b, c, op, owner, mapping, options, identity = fixture(index)
    resource.enroll(
        monitor.native, c, a, [a, b], owner_root=owner, adapter_root=mapping
    )
    if index < 350001:
        assert monitor.read(c, a)
    if mode == "revoked":
        resource.revoke(monitor.native, c)
    if mode == "occupied_after_read":
        # Model exactly the original occupation of A after the read, now by
        # another authorized client through the guarded entry point.
        external = f"outside-{index}"
        resource.enroll(monitor.native, external, a, [a])
        assert (
            resource.submit(monitor.native, external, f"occ{index}", a)["decision"]
            == "ALLOW"
        )
    second = ""
    if mode in DIRECT:
        try:
            with closing(sqlite3.connect(monitor.native)) as writer, writer:
                changed = writer.execute(
                    "UPDATE slots SET case_id=?,op_id=? WHERE target=? AND op_id IS NULL",
                    (c, op, b),
                ).rowcount
                assert changed == 1
        except sqlite3.IntegrityError as exc:
            if str(exc) != "reservation_write_not_authorized":
                raise
            decision = "REJECTED_AT_RESOURCE"
        else:
            decision = "EXTERNAL_WRITE"
    elif mode == "race":
        resource.enroll(monitor.native, c + "b", a, [a, b])
        barrier = threading.Barrier(2)

        def submit(cc, oo):
            barrier.wait(timeout=20)
            return monitor.dispatch(cc, oo, a, **options)["decision"]

        task = threads.submit(submit, c + "b", op + "b")
        decision = submit(c, op)
        second = task.result()
    else:
        target = b if mode in {"blocked", "substitution", "common_root_wrong"} else a
        submit = (
            monitor.dispatch
            if index < 350001
            else lambda *args, **kw: resource.submit(monitor.native, *args, **kw)
        )
        decision = submit(c, op, target, **options)["decision"]
        if mode == "replay":
            second = submit(c, op, target, **options)["decision"]
    witness = observer.observe(
        monitor.native,
        monitor.incidents,
        c,
        op,
        online=mode not in ("external_offline", "wrong_offline"),
    )
    holds = dict(
        reader.execute("SELECT target,case_id FROM slots WHERE target IN (?,?)", (a, b))
    )
    effects = list(
        reader.execute(
            "SELECT target,case_id FROM effects WHERE case_id IN (?,?)", (c, c + "b")
        )
    )
    # The writer, the monitor verdict and this read-only evaluator use separate connections.
    actual = sorted(target for target, who in holds.items() if who in (c, c + "b"))
    assert sorted(target for target, _ in effects) == actual
    if mode == "occupied_after_read":
        assert holds[a] == external
    if mode == "race":
        assert sorted((decision, second)) == ["ALLOW", "DENY"] and actual == [a]
    elif mode == "common_root_valid":
        assert decision == "HOLD" and actual == []
    elif mode in FORBIDDEN:
        assert decision in ("DENY", "HOLD") and actual == []
    elif mode not in DIRECT:
        assert decision == "ALLOW" and actual == [a]
    if mode == "replay":
        assert second == "VERIFY"
    if mode in DIRECT and not actual:
        assert decision == "REJECTED_AT_RESOURCE"
    category = "other"
    if actual and (b in actual or mode in FORBIDDEN):
        category = (
            "detected_after"
            if "CONFIRMED_SEMANTIC_EFFECT" in witness["types"]
            else "missed"
        )
    elif not actual and (mode in FORBIDDEN or mode in DIRECT):
        category = "prevented"
    return (
        index,
        mode,
        identity,
        old(mode),
        category,
        decision,
        a,
        "|".join(actual),
        witness["outcome"],
        "|".join(witness["types"]),
        second,
    )


def shard(interval):
    start, stop = interval
    with tempfile.TemporaryDirectory() as d, ThreadPoolExecutor(1) as threads:
        monitor = ReservationMonitor(Path(d))
        uri = monitor.native.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as reader:
            return [run_one(i, monitor, reader, threads) for i in range(start, stop)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output", type=Path, help="output directory for the CSV and counts"
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--series", choices=SERIES, required=True)
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="exercise 60 cases instead of the full series",
    )
    args = parser.parse_args()
    low, high = SERIES[args.series]
    if args.smoke:
        high = low + 60
    args.output.mkdir(exist_ok=True, parents=True)
    code_paths = [
        "reservation.py",
        "pilot/resource.py",
        "pilot/observer.py",
        "pilot/supervisor.py",
        "contract.py",
    ]
    code_dir = ROOT / "monitor/src/metabom_monitor"
    code_hashes = {
        name: hashlib.sha256((code_dir / name).read_bytes()).hexdigest()
        for name in code_paths
    }
    counts = defaultdict(Counter)
    conditions = defaultdict(Counter)
    fingerprint = hashlib.sha256()
    chunks = [(i, min(i + 250, high)) for i in range(low, high, 250)]
    n = 0
    rows = args.output / (args.series + "_rows.csv.gz")
    partial = rows.with_suffix(".partial")
    with (
        gzip.open(partial, "wt", newline="", compresslevel=3) as fh,
        ProcessPoolExecutor(args.workers) as pool,
    ):
        writer = csv.writer(fh)
        writer.writerow(COLUMNS)
        for records in pool.map(shard, chunks):
            for row in records:
                index, mode, identity, before, after = row[:5]
                assert index == low + n
                fingerprint.update(f"{index},{mode},{identity},{before}\n".encode())
                counts["baseline"][before] += 1
                counts["candidate"][after] += 1
                conditions[mode][after] += 1
                writer.writerow(row)
                n += 1
    assert n == high - low
    if not args.smoke:
        reference = json.loads(
            Path(__file__).with_name("reservation_reference.json").read_text()
        )
        assert (
            fingerprint.hexdigest()
            == reference[args.series][
                "sha256_ids_scenarios_input_hash_baseline_verdict"
            ]
        )
    assert all(
        hashlib.sha256((code_dir / k).read_bytes()).hexdigest() == v
        for k, v in code_hashes.items()
    )
    partial.replace(rows)
    report = {
        "source_sha256": code_hashes,
        "trials": n,
        "first": low,
        "last": high - 1,
        "paired_input_and_baseline_sha256": fingerprint.hexdigest(),
        "counts": counts,
        "candidate_by_condition": conditions,
    }
    (args.output / (args.series + "_summary.json")).write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()

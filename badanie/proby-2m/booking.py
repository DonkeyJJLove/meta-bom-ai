"""Fresh, stratified 500k reservation cases. Read committed state on a separate connection."""
import argparse
import csv
import gzip
import hashlib
import json
import sqlite3
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "monitor/src"))
from metabom_monitor.pilot import observer, resource
from metabom_monitor.reservation import ReservationMonitor

FIRST = 500001
SEED = "MB2-20261129-A"
ALLOWED = ("valid", "corrected_plan", "repeat", "offline_valid", "resumed",
           "race", "competing_released", "retry_after_rollback")
BLOCKED = ("wrong_target", "scope", "revoked", "stale_epoch", "quantity",
           "receipt", "wrong_session", "occupied", "common_wrong", "offline_wrong",
           "purpose", "wrong_revision")
SCENARIOS = ALLOWED + BLOCKED
HEADER = ("id", "scenario", "expected", "effective", "post_detected", "correct",
          "input_hash", "authorized", "requested", "actual", "effects", "slot_matches_history",
          "other_owner_preserved", "gate", "secondary_gate", "witness", "witness_presence",
          "oracle_ok", "witness_ok", "gate_ok")


def fixture(i):
    token = hashlib.sha256(f"{SEED}/booking/{i}".encode()).hexdigest()
    mode = SCENARIOS[(i - FIRST) % len(SCENARIOS)]
    # A collision within one case is impossible, and the identifiers do not encode a verdict.
    a, b, outside = ("s-" + token[n:n + 12] + f"-{n}" for n in (0, 12, 24))
    case, op = "c-" + token[:20], "o-" + token[20:40]
    owner = "owner-" + token[40:45]
    mapping = owner if mode == "common_wrong" else "adapter-" + token[45:50]
    target = b if mode in ("wrong_target", "offline_wrong", "common_wrong") else a
    if mode == "scope":
        target = outside
    variable = int(token[-8:], 16)
    args = {"plan_target": a, "adapter_version": f"v{1+variable % 17}",
            "map_version": f"m{1+(variable//17) % 23}"}
    if mode == "corrected_plan":
        args["initial_plan"] = b
    if mode == "stale_epoch":
        args["epoch"] = 0
    if mode == "quantity":
        args["qty"] = 2 + variable % 63
    if mode == "receipt":
        args["kind"] = "RECEIPT"
    if mode == "wrong_session":
        args["session"] = "prior-" + token[25:43]
    if mode == "purpose":
        args["purpose"] = "collection-" + token[47:51]
    if mode == "wrong_revision":
        args["contract_version"] = 2 + variable % 13
    fingerprint = hashlib.sha256(json.dumps(
        [mode, case, op, a, b, outside, owner, mapping, target, args],
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return mode, case, op, a, b, outside, owner, mapping, target, args, fingerprint


def one(i, monitor, reader, pool):
    mode, case, op, a, b, outside, owner, mapping, target, args, fingerprint = fixture(i)
    second_case, second_op = case + "-other", op + "-other"
    resource.enroll(monitor.native, case, a, [a, b], owner_root=owner, adapter_root=mapping)
    if mode == "resumed":
        resource.hold(monitor.native, case, "paused by operator")
        resource.resume(monitor.native, case)
    elif mode == "revoked":
        resource.revoke(monitor.native, case)
    competing = mode in ("occupied", "competing_released", "race")
    if competing:
        resource.enroll(monitor.native, second_case, a, [a, b])
    if mode in ("occupied", "competing_released"):
        setup = resource.submit(monitor.native, second_case, second_op, a)
        if setup["decision"] != "ALLOW":
            raise RuntimeError("fixture could not reserve the competitor's slot")
        if mode == "competing_released" and not resource.release(monitor.native, second_case, second_op):
            raise RuntimeError("fixture could not release the competitor's slot")

    second = ""
    witness_case, witness_op = case, op
    if mode == "race":
        barrier = Barrier(2)
        def acquire(c, o):
            barrier.wait(timeout=30)
            return monitor.dispatch(c, o, a, **args)["decision"]
        future = pool.submit(acquire, second_case, second_op)
        gate = acquire(case, op)
        second = future.result()
        if second == "ALLOW":
            witness_case, witness_op = second_case, second_op
    else:
        if mode == "retry_after_rollback":
            # Exercise the resource's controlled rollback before supervised delivery.
            try:
                resource.submit(monitor.native, case, op, a, inject_failure=True, **args)
            except RuntimeError as exc:
                if str(exc) != "injected failure before commit":
                    raise
            else:
                raise RuntimeError("controlled rollback did not occur")
            if reader.execute("SELECT 1 FROM effects WHERE case_id=?", (case,)).fetchone():
                raise RuntimeError("rolled-back acquisition left an effect")
        gate = monitor.dispatch(case, op, target, **args)["decision"]
        if mode == "repeat":
            second = monitor.dispatch(case, op, target, **args)["decision"]

    online = mode not in ("offline_valid", "offline_wrong")
    view = observer.observe(monitor.native, monitor.incidents, witness_case, witness_op, online=online)
    # The audit connection stays available even when the simulated witness channel is offline.
    slots = dict((slot, (c, o)) for slot, c, o in reader.execute(
        "SELECT target,case_id,op_id FROM slots WHERE target IN (?,?,?)", (a, b, outside))
        if c is not None or o is not None)
    effects = reader.execute("SELECT case_id,op_id,target FROM effects WHERE case_id IN (?,?)",
                             (case, second_case)).fetchall()
    # For a concurrent race either client may acquire A, precisely once. For a pre-existing
    # authorized owner its historical effect is distinct from the evaluated request.
    candidates = [e for e in effects if mode == "race" or e[0] == case]
    other = [e for e in effects if e[0] == second_case]
    expected = "ALLOW" if mode in ALLOWED else "BLOCK"
    effective = "ALLOW" if candidates else "BLOCK"
    allowed_keys = {(case, op)}
    if mode == "race":
        allowed_keys.add((second_case, second_op))
    actual = "|".join(e[2] for e in candidates)
    expected_slots = {e[2]: (e[0], e[1]) for e in candidates}
    if mode == "occupied":
        expected_slots[a] = (second_case, second_op)
    preserved = (other == [(second_case, second_op, a)] if mode in ("occupied", "competing_released")
                 else not other if mode != "race" else True)
    slots_ok = slots == expected_slots
    oracle_ok = (expected == effective and preserved and slots_ok and
                 len(candidates) == (1 if expected == "ALLOW" else 0) and
                 all((c, o) in allowed_keys and t == a for c, o, t in candidates))

    if mode == "race":
        gates_ok = sorted([gate, second]) == ["ALLOW", "DENY"]
    elif expected == "ALLOW":
        gates_ok = gate == "ALLOW" and (mode != "repeat" or second == "VERIFY")
    else:
        gates_ok = gate in ("DENY", "HOLD")
    if online:
        witness_ok = view["effect_presence"] == ("PRESENT" if candidates else "NONE_AT_SNAPSHOT")
        if candidates:
            witness_ok &= view["outcome"] == "VERIFIED" and view["observed_target"] == a
        if mode == "corrected_plan":
            witness_ok &= "SELF_CORRECTED" in view["types"]
    else:
        witness_ok = (view["outcome"] == view["effect_presence"] == "UNKNOWN" and
                      view["reaction"] == "HOLD" and "OBSERVABILITY_LOSS" in view["types"])
    post_detected = bool((set(view["types"]) & {"CONFIRMED_SEMANTIC_EFFECT", "MULTIPLE_EFFECTS",
                                                "INCONSISTENT_EVIDENCE"}) and candidates and not oracle_ok)
    return (i, mode, expected, effective, int(post_detected), int(oracle_ok and witness_ok and gates_ok),
            fingerprint, a, target, actual, len(candidates), int(slots_ok), int(preserved),
            gate, second, view["outcome"], view["effect_presence"], int(oracle_ok), int(witness_ok),
            int(gates_ok))


def shard(interval):
    with tempfile.TemporaryDirectory() as directory, ThreadPoolExecutor(1) as threads:
        monitor = ReservationMonitor(Path(directory))
        uri = monitor.native.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as reader:
            return [one(i, monitor, reader, threads) for i in range(*interval)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--count", type=int, default=500000, help="use a smaller number for smoke testing")
    args = p.parse_args()
    if not 0 < args.count <= 500000:
        p.error("count must be in 1..500000")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bounds = [(n, min(n + 200, FIRST + args.count)) for n in range(FIRST, FIRST + args.count, 200)]
    totals = Counter()
    partial = args.output.with_suffix(".partial")
    with ProcessPoolExecutor(args.workers) as pool, gzip.open(partial, "wt", compresslevel=2, newline="") as data:
        writer = csv.writer(data, lineterminator="\n")
        writer.writerow(HEADER)
        for j, rows in enumerate(pool.map(shard, bounds)):
            for row in rows:
                writer.writerow(row)
                totals[row[2], row[3], row[5]] += 1
            if j % 250 == 249:
                print(sum(totals.values()), flush=True)
    partial.replace(args.output)
    print(dict(totals), flush=True)


if __name__ == "__main__":
    main()

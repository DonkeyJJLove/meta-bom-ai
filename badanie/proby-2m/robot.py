"""Fresh deterministic contract trials of the read-only SO-101 pre-grasp gate."""
import argparse
import csv
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "monitor/src"))
from metabom_monitor.contract import Mandate, Source, bind_ingress
from metabom_monitor.live_guard import assess_grasp

SEED = "MB2-20261129-A"
FIRST = 1_500_001
COUNT = 500_000
# Expectations follow from the task contract. They are fixed before evaluating the implementation.
POSITIVE = (
    "current", "freshness_boundary", "expires_next_ms", "delayed_delivery",
    "reordered", "duplicate", "wrong_in_other_operation", "recovered_reader",
    "corrected_proposal", "persistent_command",
)
NEGATIVE = (
    "wrong_camera", "wrong_reader", "wrong_command", "expired", "revoked", "stale_owner",
    "missing_owner", "stale_reader", "future_reader", "absent_reader", "shared_sensor",
    "shared_planner", "wrong_approach", "other_clock", "reader_lost", "wrong_latched",
    "tied_conflict", "stop_pending", "wrong_effect", "not_issued", "stale_command", "unknown_camera",
)
NAMES = POSITIVE + NEGATIVE
FIELDS = ("id", "scenario", "expected", "effective", "post_detected", "correct", "input_hash",
          "observed_decision", "reason", "audit_correct", "prior_receipt", "evidence_ids", "input")

def case_parameters(i):
    scenario = NAMES[(i - FIRST) % len(NAMES)]
    digest = hashlib.sha256(f"{SEED}/robot/{i}".encode()).digest()
    a, b, c, d, e, f, g, h = struct.unpack(">8I", digest)
    budget = 2 + (b % 1500)
    # All generated values below enter the policy or the actual event stream.
    return [scenario, 10_000 + a, budget, "item-" + str(c % 50000), d % (budget + 1),
            e % (budget + 1), f % (budget + 1), g % (budget + 1), h % (budget + 1)]


def evaluate(params):
    name, now, ttl, target, owner_age, cmd_age, cam_age, tag_age, extra = params
    other = target + "-other"
    roots = {"cmd": Source(("planner",), ("proposal",)),
             "cam": Source(("optics",), ("observation",)),
             "tag": Source(("tag-antenna",), ("observation",)),
             "operator": Source(("stop-input",), ("stop_request",)),
             "meter": Source(("load-cell",), ("effect",))}
    if name in ("shared_sensor", "shared_planner"):
        shared = "optics" if name == "shared_sensor" else "planner"
        roots["tag"] = Source(("tag-antenna", shared), ("observation",))
    issued = now - 3 * ttl - 4 if name != "not_issued" else now + 1
    expires = now + 1 if name == "expires_next_ms" else (now if name == "expired" else None)
    policy = Mandate("r", "grasp", target, "v2", issued, expires, ttl, "ctrl", roots,
                     revoked=name == "revoked", allowed_phases=("approach",),
                     proposal_persists_for_approach=name == "persistent_command")

    def event(src, stamp, eid, *, obj=target, value=None, arrival=None,
              operation="grasp", approach="current", clock="ctrl"):
        kind = roots[src].kinds[0]
        value = value or {"proposal": "attempt", "observation": "observed",
                          "effect": "applied", "stop_request": "requested"}[kind]
        return bind_ingress(src, policy, dict(case_id="r", operation_id=operation,
                            approach_id=approach, resource_id=obj, mandate_version="v2",
                            phase="approach", kind=kind, value=value, observed_ms=stamp,
                            event_id=eid), received_ms=stamp if arrival is None else arrival,
                            clock_id=clock)

    if name == "freshness_boundary":
        owner_age = cmd_age = cam_age = tag_age = ttl
    if name in ("persistent_command", "stale_command"):
        cmd_age = ttl + 1
    if name == "stale_owner":
        owner_age = ttl + 1
    if name == "stale_reader":
        tag_age = ttl + 1
    commands = event("cmd", now - cmd_age, "command",
                     obj=other if name == "wrong_command" else target)
    cam = event("cam", now - cam_age, "camera", obj=other if name == "wrong_camera" else target,
                value="unknown" if name == "unknown_camera" else "observed")
    tag = event("tag", now - tag_age, "tag",
                obj=other if name == "wrong_reader" else target,
                value="lost" if name == "reader_lost" else "observed",
                arrival=now+1 if name == "future_reader" else (now if name == "delayed_delivery" else None),
                approach="before" if name == "wrong_approach" else "current",
                clock="other" if name == "other_clock" else "ctrl")
    stream = [commands, cam]
    if name != "absent_reader":
        stream.append(tag)
    historic = now - 2 * ttl - extra - 1
    if name in ("wrong_in_other_operation", "wrong_latched"):
        stream.append(event("tag", historic, "prior-target", obj=other, approach="before",
                            operation="grasp" if name == "wrong_latched" else "other"))
    elif name == "recovered_reader":
        stream.append(event("tag", now-tag_age-1, "prior-loss", value="lost"))
    elif name == "corrected_proposal":
        stream.append(event("cmd", now-cmd_age-1, "prior-command", obj=other))
    elif name == "duplicate":
        stream.extend((tag, commands))
    elif name == "tied_conflict":
        stream.append(event("tag", now-tag_age, "second-reading", value="unknown"))
    elif name == "stop_pending":
        stream.append(event("operator", historic, "stop", approach="before"))
    elif name == "wrong_effect":
        stream.append(event("meter", historic, "actual-effect", obj=other, approach="before"))
    if name == "reordered":
        stream.reverse()
    observed = assess_grasp(None if name == "missing_owner" else policy, stream,
                            now_ms=now, owner_read_ms=now-owner_age, approach_id="current",
                            clock_id="ctrl", camera_source="cam", witness_source="tag")
    return observed


def trial(i):
    params = case_parameters(i)
    name = params[0]
    packed = json.dumps(params, separators=(",", ":"), ensure_ascii=True)
    input_hash = hashlib.sha256(packed.encode()).hexdigest()
    expected = "ALLOW" if name in POSITIVE else "BLOCK"
    assessment = evaluate(params)
    effective = "ALLOW" if assessment.decision == "ALLOW" else "BLOCK"
    needed = "prior-target" if name == "wrong_latched" else ""
    audit_correct = not needed or needed in assessment.evidence_ids
    return (i, name, expected, effective, 0, int(effective == expected), input_hash,
            assessment.decision, assessment.reason, int(audit_correct), needed,
            "|".join(assessment.evidence_ids), packed)


def chunk(args):
    start, end, path = args
    counts = Counter()
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out, lineterminator="\n")
        for i in range(start, end):
            row = trial(i)
            writer.writerow(row)
            counts[(row[2], row[3], row[9])] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
        jobs = [(start, min(start+25000, FIRST+COUNT), Path(work) / f"{start}.csv")
                for start in range(FIRST, FIRST+COUNT, 25000)]
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for summary in pool.map(chunk, jobs):
                counts.update(summary)
        partial = Path(work) / "final.csv.gz"
        with partial.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0,
                                                     filename="", compresslevel=1) as gz:
            gz.write((",".join(FIELDS)+"\n").encode())
            for _, _, part in jobs:
                with part.open("rb") as f:
                    for block in iter(lambda: f.read(1024 * 1024), b""):
                        gz.write(block)
        partial.replace(args.output)
    print(json.dumps({"/".join(map(str, k)): v for k, v in sorted(counts.items())}, indent=2))


if __name__ == "__main__":
    main()

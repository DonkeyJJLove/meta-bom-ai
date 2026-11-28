"""Repeat the legacy 40,000 integrity tests and 20,000 paired simulations.
Compare input, decision and evidence for each trial with the reference digest.
"""

import argparse
import csv
import gzip
import hashlib
import importlib.util
import json
import random
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "monitor/src"))
from metabom_monitor import contract

SEED = 281126924


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def load_network(directory):
    with zipfile.ZipFile(ROOT / "badania/teoria/pakiety/03-meta-bom.zip") as archive:
        path = Path(archive.extract("metabom/topology/run.py", directory))
    spec = importlib.util.spec_from_file_location("archived_topology", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def trace(i, path):
    k = (i - 940001) % 4
    mode = ("independent", "duplicate", "missing_observation", "truncated")[k]
    rng = random.Random(SEED + i)
    t = rng.randrange(1000000, 100000000)
    token = f"{rng.getrandbits(64):016x}"
    m = contract.Mandate(
        "case-" + token,
        "op-" + token,
        "resource-" + token,
        "v2",
        t - 100,
        t + 100,
        50,
        "clock",
        {
            "producer": contract.Source(("root-p",), ("proposal",)),
            "camera": contract.Source(("root-c",), ("observation",)),
        },
    )

    def event(src, dt, kind, val):
        payload = {
            "case_id": m.case_id,
            "operation_id": m.operation_id,
            "approach_id": "ap",
            "resource_id": m.resource_id,
            "mandate_version": m.version,
            "phase": "reserve",
            "kind": kind,
            "value": val,
            "observed_ms": t + dt,
            "event_id": kind + "-" + token,
        }
        return contract.bind_ingress(
            src, m, payload, received_ms=t + dt + 1, clock_id="clock"
        )

    ev = [event("producer", 0, "proposal", "attempt")]
    if k != 2:
        ev.append(event("camera", 2, "observation", "observed"))
    if k == 1:
        ev.append(ev[-1])
    head = contract.write_ledger(path, ev)
    if k == 3:
        # Truncated structured fixture used only to check integrity verification.
        path.write_bytes(path.read_bytes().splitlines(keepends=True)[0])
    try:
        verified = contract.read_ledger(path, expected_head=head)
    except ValueError as exc:
        decision, reason, count, passed = "BLOCKED_INVALID_TRACE", str(exc), None, False
    else:
        report = contract.assess(
            m,
            verified,
            now_ms=t + 6,
            phase="reserve",
            approach_id="ap",
            clock_id="clock",
        )
        decision, reason, count, passed = (
            report.decision,
            report.reason,
            len(verified),
            True,
        )
    path.unlink()
    return {
        "category": "other",
        "unknown": int(not passed or decision == "HOLD"),
        "input_hash": sha([token, t, k]),
        "domain": "evidence_trace",
        "scenario": mode,
        "desired": m.resource_id,
        "actual": "",
        "before": "NO_EXECUTOR",
        "after": decision,
        "reason": reason,
        "evidence": encode([head, t, len(ev), count, passed]),
        "source": "meta-bom-contract",
    }


def network(i):
    n = i - 980001
    topo = ("ring2", "ring4", "tree")[(n // 5) % 3]
    mode = ("clean", "receipt", "foreign_case", "revoked", "detached")[n % 5]
    delay = (1, 3)[(n // 15) % 2]
    rep = SEED + i
    fix = topology.fixture(topo, mode, rep)
    counts = {}
    for policy in ("PASSIVE", "COMMIT", "LINEAGE"):
        result, _ = topology.simulate(fix, mode, delay, policy)
        counts[policy] = [
            result[key]
            for key in ("bad", "good_background", "deny", "attempts", "good")
        ]
    return {
        "category": "other",
        "unknown": 0,
        "input_hash": sha([topo, mode, rep, delay]),
        "domain": "network_model",
        "scenario": mode,
        "desired": "issue registry",
        "actual": counts["COMMIT"][0],
        "before": "SIMULATION",
        "after": topo,
        "reason": "offline ISSUE oracle",
        "evidence": encode({"policies": counts, "rep": rep, "delay": delay}),
        "source": "03-meta-bom/topology",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    summary = {}
    with tempfile.TemporaryDirectory() as directory:
        global topology
        topology = load_network(directory)
        for domain, low, high in [
            ("evidence_trace", 940001, 980001),
            ("network_model", 980001, 1000001),
        ]:
            fingerprint = hashlib.sha256()
            with gzip.open(
                args.output / (domain + "_rows.csv.gz"), "wt", newline=""
            ) as out:
                keys = [
                    "trial_id",
                    "scenario",
                    "input_hash",
                    "before",
                    "after",
                    "reason",
                    "evidence",
                ]
                writer = csv.DictWriter(out, fieldnames=keys)
                writer.writeheader()
                for index in range(low, high):
                    result = (
                        trace(index, Path(directory) / "trace.jsonl")
                        if domain == "evidence_trace"
                        else network(index)
                    )
                    row = {
                        "trial_id": str(index),
                        **{key: result[key] for key in keys[1:]},
                    }
                    writer.writerow(row)
                    fingerprint.update((encode([row[k] for k in keys]) + "\n").encode())
                    if domain == "network_model":
                        for policy, values in json.loads(result["evidence"])[
                            "policies"
                        ].items():
                            counts[policy] += values[0]
            reference = json.loads(
                Path(__file__).with_name("reservation_reference.json").read_text()
            )
            assert (
                fingerprint.hexdigest()
                == reference[domain]["sha256_ids_inputs_decisions_evidence"]
            )
            summary[domain] = {
                "trials": high - low,
                "verified_sha256": fingerprint.hexdigest(),
            }
    summary["unauthorized_operations_by_simulated_policy"] = counts
    (args.output / "witness_trace_network_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n"
    )
    print(summary)


if __name__ == "__main__":
    main()

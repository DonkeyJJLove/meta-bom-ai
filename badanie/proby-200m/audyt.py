"""Recount decision and state outcomes from all indexed trial bytes, using independent strata."""
import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path


SIZE = 50_000_000
# Domain: first global ID, rotation of the 16 cases, number of authorized strata.
PROFILES = {"shop": (1, 0, 6), "booking": (50_000_001, 7, 4),
            "m7": (100_000_001, 0, 4), "robot": (150_000_001, 0, 4)}
COMMITMENT_FIELDS = {"shop": "observed_digest", "booking": "observations_fnv64",
                     "m7": "rolling_witness_hash", "robot": "input_response_sha256"}
METRICS = ("trials", "expected_allow", "expected_block", "right_binary_decision",
           "false_allow", "false_block", "right_state", "right_reason_or_evidence",
           "passed_all", "input_label_errors", "forbidden_effect",
           "effect_marked_post_detected", "effect_without_marked_post_detection",
           "wrong_state_on_expected_allow", "required_blocks_with_verified_outcome",
           "required_allows_with_verified_outcome", "unresolved_state_on_failed_required_allow")


def checksum_bytes(data):
    return hashlib.sha256(data).hexdigest()


def summarize_counts(hist, domain, expected_allow):
    result = Counter({key: 0 for key in METRICS})
    for status, n in hist.items():
        if status > 31:
            raise ValueError(f"unknown bits in status {status:#x} in {domain}")
        recorded_allow = bool(status & 1)
        actual_allow = bool(status & 2)
        state_ok = bool(status & 4)
        evidence_ok = bool(status & 8)
        post_detected = bool(status & 16)
        label_ok = expected_allow == recorded_allow
        binary_ok = expected_allow == actual_allow
        # Unchanged legal records and rollback of an attempted mutation are checked
        # by the native oracle in state_ok independently of the SQL return code.
        forbidden_effect = domain != "robot" and (
            (not expected_allow and (actual_allow or not state_ok))
            or (expected_allow and actual_allow and not state_ok))
        if post_detected and not forbidden_effect:
            raise ValueError(f"inapplicable post-detection status {status:#x} in {domain}")
        all_checks = label_ok and binary_ok and state_ok and evidence_ok
        tags = {"trials": True, "expected_allow": expected_allow, "expected_block": not expected_allow,
                "right_binary_decision": binary_ok, "false_allow": actual_allow and not expected_allow,
                "false_block": not actual_allow and expected_allow, "right_state": state_ok,
                "right_reason_or_evidence": evidence_ok, "passed_all": all_checks,
                "input_label_errors": not label_ok, "forbidden_effect": forbidden_effect,
                "effect_marked_post_detected": forbidden_effect and post_detected,
                "effect_without_marked_post_detection": forbidden_effect and not post_detected,
                "wrong_state_on_expected_allow": expected_allow and not state_ok,
                "required_blocks_with_verified_outcome": not expected_allow and all_checks,
                "required_allows_with_verified_outcome": expected_allow and all_checks,
                # The compressed status alone cannot distinguish a missing authorized
                # action from an untagged balance side effect on that same action.
                "unresolved_state_on_failed_required_allow": domain != "robot" and expected_allow and not actual_allow and not state_ok}
        for k, v in tags.items():
            if v:
                result[k] += n
    return result


def audit_family(directory, name, *, count=SIZE):
    first, offset, positive = PROFILES[name]
    directory = directory.resolve()
    descriptor = directory / "index.json"
    raw_index = descriptor.read_bytes()
    index = json.loads(raw_index)
    shards = index["shards"]
    if not isinstance(shards, list) or not shards:
        raise ValueError(f"empty shard index for {name}")
    if index.get("seed") != "MB200-20261129-B":
        raise ValueError(f"wrong run seed for {name}")
    cursor = first
    seen_commitments = set()
    used_files = set()
    table = [Counter() for _ in range(16)]
    raw_hash = hashlib.sha256()
    for entry in shards:
        lo, hi = entry["first"], entry["last"]
        if type(lo) is not int or type(hi) is not int or lo != cursor or not lo <= hi < first + count:
            raise ValueError(f"missing/extra/reordered/overlapping range for {name} at {cursor}")
        commitment = entry.get(COMMITMENT_FIELDS[name], "")
        length = 16 if name in ("booking", "m7") else 64
        if not re.fullmatch(rf"[0-9a-f]{{{length}}}", commitment) or commitment in seen_commitments:
            raise ValueError(f"missing, malformed or repeated evidence commitment at {lo}")
        seen_commitments.add(commitment)
        if name == "m7" and entry.get("completed") != hi - lo + 1:
            raise ValueError(f"wrong number of M7 observed effects at {lo}")
        rel = Path(entry["path"])
        path = (directory / rel).resolve()
        if rel.is_absolute() or not path.is_relative_to(directory) or path in used_files:
            raise ValueError(f"substituted/duplicated shard path for {name}: {rel}")
        used_files.add(path)
        if not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
            raise ValueError(f"malformed checksum for {rel}")
        if path.stat().st_size != hi - lo + 1:
            raise ValueError(f"incorrect status count for {rel}")
        sha = hashlib.sha256()
        with path.open("rb") as src:
            while data := src.read(1 << 20):
                raw_hash.update(data)
                sha.update(data)
                start_scene = (cursor - first + offset) % 16
                for stride in range(16):
                    table[(start_scene + stride) % 16].update(data[stride::16])
                cursor += len(data)
        if sha.hexdigest() != entry["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {rel}")
    if cursor != first + count:
        raise ValueError(f"incomplete series {name}: only {cursor-first} of {count}")
    rows = {}
    total = Counter({k: 0 for k in METRICS})
    for scene, hist in enumerate(table):
        counters = summarize_counts(hist, name, scene < positive)
        rows[str(scene)] = {"status_histogram": dict(sorted(hist.items())), "counters": dict(counters)}
        total.update(counters)
    return {"first": first, "last": cursor - 1, "shard_count": len(shards),
            "distinct_evidence_commitments": len(seen_commitments),
            "status_stream_sha256": raw_hash.hexdigest(), "producer_index_sha256": checksum_bytes(raw_index),
            "scenarios": rows, "totals": dict(total)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("results", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--domain", choices=PROFILES, action="append", help="check one or more completed series")
    args = p.parse_args()
    names = args.domain or list(PROFILES)
    if len(names) != len(set(names)):
        p.error("domain repeated")
    domains = {n: audit_family(args.results / n, n) for n in names}
    totals = {}
    for label, group in (("sqlite", [n for n in names if n != "robot"]),
                         ("software_grasp_gate", [n for n in names if n == "robot"]), ("all", names)):
        if group:
            totals[label] = {k: sum(domains[n]["totals"][k] for n in group) for k in METRICS}
    result = {"seed": "MB200-20261129-B", "release": "f92364429124e249e81e03e9ad486a1bbedc2c1e",
              "complete_four_domains": len(names) == 4, "domains": domains, "totals": totals}
    args.output.write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(totals["all"], sort_keys=True))
    return int(totals["all"]["passed_all"] != totals["all"]["trials"])


if __name__ == "__main__":
    raise SystemExit(main())

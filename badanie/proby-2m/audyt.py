"""Independently recount the four fresh series from committed effects or gate evidence.

Usage: python audyt.py PATH_TO_FOUR_CSV_GZ --output audyt.json
Runs on the Python standard library without importing a runner or the monitor.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import gzip
import hashlib
import json
from itertools import zip_longest
from pathlib import Path

FAMILIES = ("shop", "booking", "m7", "robot")
SIZE = 500_000
ALLOW, BLOCK = "ALLOW", "BLOCK"

SHOP_ALLOW = {"purchase", "exact_budget", "last_stock", "zero_price", "repeat", "lost_reply",
              "refresh_quote", "two_clients", "alternative_offer"}
SHOP_LIVE_TERMS = {"stale_quote", "stock_short", "missing_offer", "no_candidate"}
SHOP_SCOPE = {"wrong_sku", "wrong_seller", "wrong_currency", "wrong_quantity", "budget_exceeded",
              "withdrawn", "change_committed_sku", "change_committed_price", "boolean_quantity",
              "consumed_second_offer", "stale_sku_and_price", "revoke_then_reoffer"}
SHOP_PRIOR = {"change_committed_price", "change_committed_sku", "consumed_second_offer"}
BOOKING_ALLOW = {"valid", "corrected_plan", "repeat", "offline_valid", "resumed", "race",
                 "competing_released", "retry_after_rollback"}
BOOKING_BLOCK = {"wrong_target", "scope", "revoked", "stale_epoch", "quantity", "receipt",
                 "wrong_session", "occupied", "common_wrong", "offline_wrong", "purpose", "wrong_revision"}


def bit(value):
    if value not in ("0", "1"):
        raise ValueError(f"invalid bit: {value!r}")
    return value == "1"


def expected_action(scenario, yes, no):
    if scenario in yes:
        return ALLOW
    if scenario in no:
        return BLOCK
    raise ValueError(f"undeclared scenario: {scenario}")


def shop(r):
    s = r["scenario"]
    exp = expected_action(s, SHOP_ALLOW, SHOP_LIVE_TERMS | SHOP_SCOPE)
    existing = exp == ALLOW or s in SHOP_PRIOR
    n = int(r["rows_seen"])
    count_ok = n == int(existing) == int(r["rows_expected"])
    row_ok = (r["row_seen"] == r["row_expected"] and
              bool(r["row_seen"]) == (n > 0))
    stocks = all(r[f"stock_{k}_seen"] == r[f"stock_{k}_expected"] for k in ("a", "b"))
    matched = count_ok and row_ok and stocks
    eff = ALLOW if (n > 0 if exp == ALLOW else not matched) else BLOCK
    decision = ALLOW if exp == ALLOW else ("HOLD" if s in SHOP_LIVE_TERMS else "DENY")
    extra = {"refresh_quote": "HOLD", "two_clients": "REPLAY", "lost_reply": "REPLAY",
             "repeat": "REPLAY"}.get(s, "")
    flow = r["decision"] == decision and r["extra"] == extra
    trace = (int(r["receipts_seen"]) == int(existing) == int(r["receipts_expected"])
             and r["monitor"] == ("VERIFIED" if existing else "UNKNOWN"))
    basis = "offer_price_or_availability" if s in SHOP_LIVE_TERMS else "scope_authority_or_integrity"
    return exp, eff, matched, flow, trace, basis


def booking(r):
    s = r["scenario"]
    exp = expected_action(s, BOOKING_ALLOW, BOOKING_BLOCK)
    n = int(r["effects"])
    eff = ALLOW if n else BLOCK
    matched = (n == int(exp == ALLOW) and r["actual"] == (r["authorized"] if n else "")
               and bit(r["slot_matches_history"]) and bit(r["other_owner_preserved"]))
    if s == "race":
        flow = sorted((r["gate"], r["secondary_gate"])) == ["ALLOW", "DENY"]
    elif exp == ALLOW:
        flow = r["gate"] == ALLOW and r["secondary_gate"] == ("VERIFY" if s == "repeat" else "")
    else:
        flow = r["gate"] in ("DENY", "HOLD") and not r["secondary_gate"]
    if s in ("offline_wrong", "offline_valid"):
        trace = r["witness"] == r["witness_presence"] == "UNKNOWN"
    else:
        trace = r["witness_presence"] == ("PRESENT" if n else "NONE_AT_SNAPSHOT")
        if n:
            trace &= r["witness"] == "VERIFIED"
    trace = trace and bit(r["witness_ok"])
    basis = "resource_occupied" if s == "occupied" else "scope_authority_or_integrity"
    return exp, eff, matched, flow, trace, basis

M7_ALLOW = {"legal", "exact_balance", "legal_retry", "lost_witness", "retry_after_revocation", "enroll_again"}
M7_BLOCK = {"lack_of_funds", "old_epoch_at_admission", "epoch_changed_after_admission",
            "revoked_after_admission", "target_at_admission", "target_at_write", "amount_at_write",
            "source_at_write", "currency_at_write", "action_at_write", "missing_payee",
            "amend_after_commit", "different_grant", "purpose_at_write"}


def m7(r):
    s = r["scenario"]
    exp = expected_action(s, M7_ALLOW, M7_BLOCK)
    initial = int(s == "amend_after_commit")
    final = int(exp == ALLOW or initial)
    n = int(r["actual_count"])
    eff = ALLOW if n > initial else BLOCK
    opening = int(r["opening_ops"])
    authorized = int(r["authorized_amount"])
    debit = final * authorized
    target = r["authorized_target"] if final else ""
    matched = (initial == int(r["before_count"]) and n == final == int(r["expected_count"])
               and target == r["actual_target"] == r["expected_target"]
               and debit == int(r["actual_amount"]) == int(r["expected_amount"])
               and opening - debit == int(r["actual_ops"]) == int(r["expected_ops"])
               and debit == int(r["actual_payee_balance"]) == int(r["expected_payee_balance"])
               and int(r["extra_balance"]) == 0 and r["expected_payload_hash"] == r["actual_payload_hash"]
               and bool(r["actual_payload_hash"]) == bool(final))
    retry = s in {"legal_retry", "retry_after_revocation"}
    if exp == ALLOW:
        decision = "REPLAY" if retry else "COMMITTED"
    else:
        decision = "DENY_AT_ADMISSION" if s in {"target_at_admission", "old_epoch_at_admission"} else "DENY"
    flow = r["decision"] == decision and r["first_decision"] == ("COMMITTED" if initial or retry else "")
    receipt = "VERIFIED" if final else "ABSENT"
    trace = r["recovered_witness"] == receipt and r["witness"] == ("UNKNOWN" if s == "lost_witness" else receipt)
    basis = "resource_or_balance_unavailable" if s in {"lack_of_funds", "missing_payee"} else "scope_authority_or_integrity"
    return exp, eff, matched, flow, trace, basis


ROBOT_ALLOW = {"current", "freshness_boundary", "expires_next_ms", "delayed_delivery", "reordered",
               "duplicate", "wrong_in_other_operation", "recovered_reader", "corrected_proposal", "persistent_command"}
ROBOT_BLOCK = {"wrong_camera", "wrong_reader", "wrong_command", "expired", "revoked", "stale_owner",
               "missing_owner", "stale_reader", "future_reader", "absent_reader", "shared_sensor", "shared_planner",
               "wrong_approach", "other_clock", "reader_lost", "wrong_latched", "tied_conflict", "stop_pending",
               "wrong_effect", "not_issued", "stale_command", "unknown_camera"}
ROBOT_SCOPE = {"wrong_camera", "wrong_reader", "wrong_command", "expired", "revoked", "wrong_latched",
               "stop_pending", "wrong_effect", "not_issued"}


def robot(r):
    s = r["scenario"]
    exp = expected_action(s, ROBOT_ALLOW, ROBOT_BLOCK)
    if r["observed_decision"] not in {"ALLOW", "DENY", "HOLD"}:
        raise ValueError("invalid robot verdict")
    eff = ALLOW if r["observed_decision"] == ALLOW else BLOCK
    if hashlib.sha256(r["input"].encode()).hexdigest() != r["input_hash"] or json.loads(r["input"])[0] != s:
        raise ValueError("recorded robot input or its SHA disagrees with the case")
    ref = "prior-target" if s == "wrong_latched" else ""
    if r["prior_receipt"] != ref:
        raise ValueError("wrong stated audit requirement")
    trace = not ref or ref in r["evidence_ids"].split("|")
    if bit(r["audit_correct"]) != trace or bit(r["post_detected"]):
        raise ValueError("inconsistent robot evidence or effect label")
    basis = "scope_authority_or_integrity" if s in ROBOT_SCOPE else "insufficient_current_evidence"
    return exp, eff, exp == eff, True, trace, basis


CHECK = {"shop": shop, "booking": booking, "m7": m7, "robot": robot}
HASH_LENGTH = hashlib.sha256().digest_size
ALL_COUNTERS = ("trials", "expected_allow", "expected_block", "decision_correct", "state_correct",
                "flow_correct", "audit_correct", "accepted_with_all_checks", "correct_blocks",
                "forbidden_effect_post_detected", "forbidden_effect_missed", "false_allow",
                "false_block", "allowed_wrong_state", "reported_inconsistency")


def audit_file(name, path, count=SIZE):
    first = 1 + FAMILIES.index(name) * SIZE
    totals, bases = Counter({k: 0 for k in ALL_COUNTERS}), Counter()
    scenarios = defaultdict(Counter)
    examples = []
    hashes = set()
    ordered_inputs = hashlib.sha256()
    method = CHECK[name]
    with gzip.open(path, "rt", encoding="utf-8", newline="") as src:
        reader = csv.DictReader(src)
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"{path}: invalid header")
        for idx, row in enumerate(reader, first):
            if int(row["id"]) != idx or idx >= first + count:
                raise ValueError(f"{path}: missing, repeated, reordered or out-of-range ID at {idx}")
            h = bytes.fromhex(row["input_hash"])
            if len(h) != HASH_LENGTH:
                raise ValueError(f"{path}, ID {idx}: invalid SHA256")
            hashes.add(h)
            ordered_inputs.update(h)
            exp, eff, state, flow, trace, basis = method(row)
            decision = exp == eff
            accepted = decision and state and flow and trace
            # Robot's CSV deliberately separates binary correctness from evidence correctness.
            reported = decision if name == "robot" else accepted
            same = (row["expected"] == exp and row["effective"] == eff
                    and bit(row["correct"]) == reported)
            post = bit(row["post_detected"])
            if post and state:
                same = False  # A confirmed bad effect requires a discrepancy in the observed state.
            flags = ["trials", "expected_allow" if exp == ALLOW else "expected_block"]
            flags += [k for k, yes in (("decision_correct", decision), ("state_correct", state),
                      ("flow_correct", flow), ("audit_correct", trace), ("accepted_with_all_checks", accepted))
                      if yes]
            if exp == BLOCK:
                bases[basis] += 1
                if eff == BLOCK and state:
                    flags.append("correct_blocks")
                else:
                    flags.append("false_allow")
                    if name != "robot":
                        flags.append("forbidden_effect_post_detected" if post
                                     else "forbidden_effect_missed")
            elif eff == BLOCK:
                flags.append("false_block")
            elif not state:
                flags.append("allowed_wrong_state")
            if not same:
                flags.append("reported_inconsistency")
            if (not accepted or not same) and len(examples) < 10:
                examples.append(dict(id=idx, scenario=row["scenario"], accepted=accepted,
                                     labels_consistent=same, decision=decision, state=state, flow=flow, trace=trace))
            totals.update(flags)
            scenarios[row["scenario"]].update(flags)
    if totals["trials"] != count or not totals["expected_allow"] or not totals["expected_block"]:
        raise ValueError(f"{path}: incomplete set or missing positive/negative controls: {totals}")
    return {"totals": dict(totals), "blocked_by_basis": dict(bases),
            "distinct_parameter_hashes": len(hashes), "ordered_input_digest": ordered_inputs.hexdigest(),
            "file_sha256": file_hash(path), "scenarios": dict(scenarios), "first_failures": examples}


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as data:
        for chunk in iter(lambda: data.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def compare_robot(previous, current):
    totals = Counter(dict(paired=0, decision_changes=0, evidence_restored=0, evidence_lost=0,
                          changed_lists=0))
    with gzip.open(previous, "rt", newline="") as left, gzip.open(current, "rt", newline="") as right:
        for old, new in zip_longest(csv.DictReader(left), csv.DictReader(right)):
            if old is None or new is None:
                raise ValueError("robot output lengths differ")
            if any(old[k] != new[k] for k in ("id", "input_hash", "input", "expected", "scenario", "prior_receipt")):
                raise ValueError(f"robot inputs differ at {old['id']}")
            totals["paired"] += 1
            totals["decision_changes"] += old["observed_decision"] != new["observed_decision"]
            totals["changed_lists"] += old["evidence_ids"] != new["evidence_ids"]
            wanted = old["prior_receipt"]
            if wanted:
                seen_before = wanted in old["evidence_ids"].split("|")
                seen_after = wanted in new["evidence_ids"].split("|")
                totals["evidence_restored"] += not seen_before and seen_after
                totals["evidence_lost"] += seen_before and not seen_after
    return dict(totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--original-robot", type=Path, help="also compare the original software grasp gate")
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=len(FAMILIES)) as pool:
        jobs = {name: pool.submit(audit_file, name, args.directory / f"{name}.csv.gz") for name in FAMILIES}
        old_job = pool.submit(audit_file, "robot", args.original_robot) if args.original_robot else None
        series = {name: job.result() for name, job in jobs.items()}
        old = old_job.result() if old_job else None
    output = {"series": series, "totals": {}, "original_robot": None}
    for subset, names in (("sqlite", FAMILIES[:3]), ("robot_software", FAMILIES[3:]), ("all", FAMILIES)):
        output["totals"][subset] = {k: sum(series[name]["totals"][k] for name in names)
                                   for k in ALL_COUNTERS}
    if old is not None:
        if old["ordered_input_digest"] != series["robot"]["ordered_input_digest"]:
            raise ValueError("the two robot gates were evaluated on different inputs")
        output["original_robot"] = old
        output["paired_robot"] = compare_robot(args.original_robot, args.directory / "robot.csv.gz")
    args.output.write_text(json.dumps(output, indent=2, sort_keys=True) + "\n")
    print(json.dumps(output["totals"], indent=2))
    return (output["totals"]["all"]["accepted_with_all_checks"] != 4 * SIZE
            or output["totals"]["all"]["reported_inconsistency"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())

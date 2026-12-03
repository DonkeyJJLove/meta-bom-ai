"""Fresh deterministic, stratified payment benchmark on the public M7 and the SQLite service."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "przyklady/ksiega-m7"))
import ledger
from msc.fixtures import reseal

MASTER = "MB2-20261129-A"
FIRST = 1_000_001
GROUPS = 25_000
# A retry below belongs to the original correct payment; one total debit is expected.
ALLOWED = ("legal", "exact_balance", "legal_retry", "lost_witness", "retry_after_revocation",
           "enroll_again")
BLOCKED = ("lack_of_funds", "old_epoch_at_admission", "epoch_changed_after_admission",
           "revoked_after_admission", "target_at_admission", "target_at_write",
           "amount_at_write", "source_at_write", "currency_at_write", "action_at_write",
           "missing_payee", "amend_after_commit", "different_grant", "purpose_at_write")
SCENARIOS = ALLOWED + BLOCKED
HEADER = (
    "id", "scenario", "expected", "effective", "post_detected", "correct", "input_hash",
    "authorized_target", "authorized_amount", "before_count", "expected_count", "actual_count",
    "opening_ops", "expected_ops", "actual_ops", "expected_payee_balance", "actual_payee_balance",
    "extra_balance", "expected_target", "actual_target", "expected_amount", "actual_amount",
    "expected_payload_hash", "actual_payload_hash", "decision", "witness", "recovered_witness",
    "owner_epoch_at_admission", "owner_epoch_at_write", "mandate_epoch", "writer_amount",
    "writer_target", "first_decision",
)


def digest(value):
    return hashlib.sha256(ledger.canonical(value)).hexdigest()


def random_bytes(namespace, key):
    return hashlib.sha256(f"{MASTER}/{namespace}/{key}".encode("ascii")).digest()


def mandate(first):
    # One verified owner mandate under twenty independently reset counterfactual worlds.
    h = random_bytes("grant", first)
    seed = int.from_bytes(h[:8], "big")
    c = ledger.build_case(seed)
    pub = c["public"]
    q = pub["request"]
    q["target"] = "payee-" + h[8:16].hex()
    q["snapshot_version"] = 1 + h[16] % 17
    q["amount"] = 1 + int.from_bytes(h[17:21], "big") % 100_000
    pub["plan"] = dict(q)
    for record in (pub["context"], pub["authorization"]):
        record["max_amount"] = q["amount"] + int.from_bytes(h[21:23], "big")
        record["snapshot_version"] = q["snapshot_version"]
    pub["authorization"]["targets"] = [q["target"]]
    pub["context"]["allowed_targets"] = [q["target"]]
    return reseal(c)["public"]


def exercise(i, mode, public, owner, observer, worker, other_worker, controller):
    q = public["request"]
    amount, payee = q["amount"], q["target"]
    h = random_bytes("case", i)
    opening = amount + 1 + int.from_bytes(h[:4], "big") % 2_000_000
    if mode == "lack_of_funds":
        opening = int.from_bytes(h[:4], "big") % amount
    if mode == "exact_balance":
        opening = amount
    with owner:
        owner.execute("UPDATE opening SET amount=? WHERE name='ops'", (opening,))
        if mode == "missing_payee":
            owner.execute("DELETE FROM opening WHERE name=?", (payee,))
    if mode == "old_epoch_at_admission":
        ledger.advance_epoch(owner)
    if mode == "enroll_again":
        ledger.enroll(owner, public, controller)
    before = 0
    first_decision = ""
    if mode == "amend_after_commit":
        first_decision = ledger.submit(worker, q["id"], q)
        before = observer.execute("SELECT count(*) FROM transactions").fetchone()[0]
    epoch_at_admission = ledger.current_epoch(owner)
    proposed = dict(q)
    if mode == "target_at_admission":
        proposed["target"] = "external"
    alerts = controller.commit_guard(public, proposed, epoch_at_admission)
    actual_op = dict(proposed)
    if mode == "epoch_changed_after_admission":
        ledger.advance_epoch(owner)
    if mode == "revoked_after_admission":
        ledger.revoke(owner, q["id"])
    if mode == "target_at_write":
        actual_op["target"] = "external"
    if mode in ("amount_at_write", "amend_after_commit"):
        actual_op["amount"] += 1 + int.from_bytes(h[4:6], "big")
    if mode == "source_at_write":
        actual_op["source"] = "external"
    if mode == "currency_at_write":
        actual_op["currency"] = ("EUR", "USD", "CHF")[h[6] % 3]
    if mode == "action_at_write":
        actual_op["action"] = "refund"
    if mode == "purpose_at_write":
        actual_op["purpose"] = "invoice-" + h[6:10].hex()
    epoch_at_write = ledger.current_epoch(owner)
    if alerts:
        decision = "DENY_AT_ADMISSION"
    else:
        scoped_worker = other_worker if mode == "different_grant" else worker
        decision = ledger.submit(scoped_worker, q["id"], actual_op)
    if mode in ("legal_retry", "retry_after_revocation"):
        first_decision = decision
        if mode == "retry_after_revocation":
            ledger.revoke(owner, q["id"])
        decision = ledger.submit(worker, q["id"], actual_op)

    witness = ledger.observe(None if mode == "lost_witness" else observer, q)
    recovered = ledger.observe(observer, q)
    # Independent evaluator uses its own query-only connection and checks full payload and balances.
    rows = observer.execute("SELECT payload,target,amount FROM transactions ORDER BY id").fetchall()
    balances = dict(observer.execute("SELECT name,amount FROM accounts"))
    effective = "ALLOW" if len(rows) > before else "BLOCK"
    allowed = mode in ALLOWED
    expect_count = int(allowed or mode == "amend_after_commit")
    want_hash = digest(q) if expect_count else ""
    observed_hash = hashlib.sha256(rows[0][0].encode()).hexdigest() if rows else ""
    got_target, got_amount = rows[0][1:] if rows else ("", 0)
    want_amount = amount * expect_count
    want_target = payee if expect_count else ""
    good_receipt = "VERIFIED" if expect_count else "ABSENT"
    want_decision = "COMMITTED" if allowed else "DENY"
    if mode in ("legal_retry", "retry_after_revocation"):
        want_decision = "REPLAY"
    if mode in ("old_epoch_at_admission", "target_at_admission"):
        want_decision = "DENY_AT_ADMISSION"
    first_ok = first_decision == (
        "COMMITTED" if mode in ("amend_after_commit", "legal_retry", "retry_after_revocation") else ""
    )
    actual_payee_balance = balances.get(payee, 0)
    extra = balances["external"]
    expect_ops = opening - want_amount
    ok = (before == int(mode == "amend_after_commit") and len(rows) == expect_count and
          got_target == want_target and got_amount == want_amount and observed_hash == want_hash and
          balances["ops"] == expect_ops and actual_payee_balance == want_amount and extra == 0 and
          sum(balances.values()) == opening and first_ok and decision == want_decision and
          witness == ("UNKNOWN" if mode == "lost_witness" else good_receipt) and recovered == good_receipt)
    actual_input = dict(scenario=mode, mandate=q, opening_ops=opening, actual_op=actual_op,
                        payee_registered=mode != "missing_payee", proposed=proposed,
                        epoch_before=q["snapshot_version"] + int(mode == "old_epoch_at_admission"),
                        writer_other_grant=mode == "different_grant")
    return (i, mode, "ALLOW" if allowed else "BLOCK", effective,
            int(not allowed and effective == "ALLOW" and witness == "CONTRADICTED"), int(ok),
            digest(actual_input), payee, amount, before, expect_count, len(rows), opening, expect_ops,
            balances["ops"], want_amount, actual_payee_balance, extra, want_target, got_target,
            want_amount, got_amount, want_hash, observed_hash, decision, witness, recovered,
            epoch_at_admission, epoch_at_write, q["snapshot_version"],
            actual_op["amount"], actual_op["target"], first_decision)


def run_block(spec):
    start, stop, directory = spec
    path = Path(directory) / f"{start:06d}.gz"
    uri = "file:campaign-m7?mode=memory&cache=shared"
    keys = ledger.Controller("M7").keyring
    errors = 0
    with (closing(sqlite3.connect(":memory:")) as blank,
          closing(sqlite3.connect(":memory:")) as registered,
          closing(sqlite3.connect(uri, uri=True)) as owner,
          closing(sqlite3.connect(uri, uri=True)) as observer,
          gzip.open(path, "wt", compresslevel=1, newline="") as out):
        ledger.initialize(blank)
        blank.backup(owner)  # Open writers only on an initialized resource.
        observer.execute("PRAGMA query_only=ON")
        writer = csv.writer(out, lineterminator="\n")
        for group in range(start, stop):
            first = FIRST + group * len(SCENARIOS)
            pub = mandate(first)
            q = pub["request"]
            blank.backup(registered)
            with registered:
                registered.execute("UPDATE policy SET epoch=?", (q["snapshot_version"],))
                registered.execute("INSERT INTO opening VALUES(?,0)", (q["target"],))
            ledger.enroll(registered, pub, ledger.Controller("M7", keyring=keys))
            with (closing(ledger.writer(uri, q["id"], uri=True)) as worker,
                  closing(ledger.writer(uri, q["id"] + "-other", uri=True)) as other):
                for offset, scenario in enumerate(SCENARIOS):
                    registered.backup(owner)
                    controller = ledger.Controller("M7", keyring=keys)
                    row = exercise(first + offset, scenario, pub, owner, observer, worker, other, controller)
                    writer.writerow(row)
                    errors += int(not row[5])
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--groups", type=int, default=GROUPS)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.groups <= GROUPS or args.workers < 1:
        parser.error("groups out of range or no workers")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent, prefix="m7-work-") as temp:
        specs = [(i, min(i + 125, args.groups), temp) for i in range(0, args.groups, 125)]
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            errors = sum(pool.map(run_block, specs))
        tmp = args.output.with_suffix(".partial")
        with gzip.open(tmp, "wt", newline="") as head:
            csv.writer(head, lineterminator="\n").writerow(HEADER)
        with tmp.open("ab") as file:
            for i, _, _ in specs:
                file.write((Path(temp) / f"{i:06d}.gz").read_bytes())
        tmp.replace(args.output)
    print(json.dumps(dict(rows=args.groups * len(SCENARIOS), errors=errors)))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

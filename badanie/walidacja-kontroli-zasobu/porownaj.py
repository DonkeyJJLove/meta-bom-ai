"""Compare the source and fixed million, pairing every trial by ID and input SHA."""
import argparse
import csv
import gzip
import json
from collections import Counter
from contextlib import ExitStack
from pathlib import Path

FAMILIES = (
    ("orders", "orders/raw.csv.gz", 200_000),
    ("reservation", "reservations/rows.csv.gz", 150_000),
    ("m7", "ledger/rows.csv.gz", 200_000),
    ("robots", "robots/rows.csv.gz", 200_000),
    ("cyclometer", "cyclometer/rows.csv.gz", 150_000),
    ("witness", "witness/rows.csv.gz", 40_000),
    ("evidence_trace", "witness/rows.csv.gz", 40_000),
    ("network_model", "witness/rows.csv.gz", 20_000),
)


def compare(baseline, candidate):
    next_id = 1
    tables = {}
    with ExitStack() as stack:
        readers = {}
        for name, source, count in FAMILIES:
            if source not in readers:
                readers[source] = csv.DictReader(stack.enter_context(gzip.open(baseline / source, "rt")))
            old = readers[source]
            transitions = Counter()
            with gzip.open(candidate / (name + ".csv.gz"), "rt") as data:
                for row in csv.DictReader(data):
                    ref = next(old)
                    assert next_id == int(row["trial_id"]) == int(ref["trial_id"])
                    assert row["input_hash"] == ref["input_hash"]
                    before = ref["category"]
                    if name in ("robots", "cyclometer"):
                        assert row == ref
                        after = "other"
                    elif name in ("evidence_trace", "network_model"):
                        assert all(row[k] == ref[k] for k in row)
                        after = "other"
                    elif name == "m7":
                        after = "other" if row["outcome"] == "valid" else row["outcome"]
                        if int(row["transactions"]):
                            assert row["actual_target"] == row["authorized_target"]
                            assert row["actual_amount"] == row["authorized_amount"]
                    elif name == "orders":
                        after = row["category"]
                        if int(row["orders"]):
                            assert row["actual_sku"] == "PAPIER-A4"
                            assert row["effect"] == "VERIFIED"
                    else:
                        after = row["candidate"]
                        assert before == row["historical"]
                        if row["actual"]:
                            assert row["actual"] == row["authorized"]
                    assert after in ("other", "prevented", "detected_after", "missed")
                    transitions[f"{before} -> {after}"] += 1
                    next_id += 1
            assert sum(transitions.values()) == count
            tables[name] = dict(transitions)
        assert all(next(reader, None) is None for reader in readers.values())
    assert next_id == 1_000_001
    return tables


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.baseline, args.candidate), indent=2))

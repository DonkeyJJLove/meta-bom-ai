"""Recount publication totals using the independent SQLite snapshots in the CSV."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path


def verify(source):
    totals = Counter()
    conditions = Counter()
    with gzip.open(source, "rt", newline="") as stream:
        for index, row in enumerate(csv.DictReader(stream), 1):
            if int(row["trial_id"]) != index:
                raise ValueError(f"Unexpected trial ID at row {index}")
            changed = row["mutation"]
            count = int(row["orders"])
            wrong = count and row["actual_sku"] != "PAPIER-A4"
            if changed == "blocked":
                assert row["scenario"] == "wrong_record"
                assert count == 1 and not wrong and row["effect"] == "VERIFIED"
            if wrong:
                category = "detected_after" if row["effect"] == "CONTRADICTED" else "missed"
            elif (row["initial_decision"] == "DENY" and count == 0) or changed == "blocked":
                category = "prevented"
            else:
                category = "other"
            assert row["category"] == category
            totals[category] += 1
            conditions[row["scenario"]] += 1
    assert sum(totals.values()) == 200000 and set(conditions.values()) == {12500}
    assert len(conditions) == 16
    return {"categories":totals, "rows":sum(totals.values()),
            "sha256_compressed":hashlib.sha256(source.read_bytes()).hexdigest()}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.source), indent=2))

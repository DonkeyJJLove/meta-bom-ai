"""Recount effectiveness using the independent slot readbacks in each trial."""

import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path


def verify(directory, name, first, stop, reference):
    counts = Counter()
    fingerprint = hashlib.sha256()
    with gzip.open(directory / (name + "_rows.csv.gz"), "rt") as src:
        for index, row in enumerate(csv.DictReader(src), first):
            assert int(row["trial_id"]) == index
            before = row["historical"]
            fingerprint.update(
                f"{index},{row['scenario']},{row['input_hash']},{before}\n".encode()
            )
            if row["actual"] and row["actual"] != row["authorized"]:
                confirmed = "CONFIRMED_SEMANTIC_EFFECT" in row["findings"].split("|")
                outcome = "detected_after" if confirmed else "missed"
            elif before != "other" and not row["actual"]:
                assert row["decision"] in ("DENY", "HOLD", "REJECTED_AT_RESOURCE")
                outcome = "prevented"
            else:
                outcome = "other"
            assert row["candidate"] == outcome
            counts[outcome] += 1
    assert sum(counts.values()) == stop - first
    assert (
        fingerprint.hexdigest()
        == reference["sha256_ids_scenarios_input_hash_baseline_verdict"]
    )
    summary = json.loads((directory / (name + "_summary.json")).read_text())
    assert summary["counts"]["candidate"] == counts
    return counts


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    args = p.parse_args()
    references = json.loads(
        Path(__file__).with_name("reservation_reference.json").read_text()
    )
    for family, low, high in [
        ("reservation", 200001, 350001),
        ("witness", 900001, 940001),
    ]:
        print(
            family, dict(verify(args.directory, family, low, high, references[family]))
        )

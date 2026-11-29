"""Pair the initial and final campaigns by exact inputs and compare their recorded outcomes."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import Counter
from itertools import zip_longest
from pathlib import Path


FAMILIES = ("shop", "booking", "m7", "robot")


def compare(family, old_file, new_file):
    first_id = FAMILIES.index(family) * 500_000 + 1
    totals = Counter()
    inputs = hashlib.sha256()
    with gzip.open(old_file, "rt", newline="") as left, gzip.open(new_file, "rt", newline="") as right:
        previous, current = csv.DictReader(left), csv.DictReader(right)
        if previous.fieldnames != current.fieldnames:
            raise ValueError(f"{family}: schema changed")
        for index, (a, b) in enumerate(zip_longest(previous, current), first_id):
            if a is None or b is None or a["id"] != b["id"] or int(a["id"]) != index:
                raise ValueError(f"{family}: unpaired case at {index}")
            if any(a[k] != b[k] for k in ("scenario", "input_hash", "expected")):
                raise ValueError(f"{family}: input differs at {index}")
            inputs.update(bytes.fromhex(a["input_hash"]))
            previous_ok = a["correct"] == "1"
            current_ok = b["correct"] == "1"
            differences = {k for k in a if a[k] != b[k]}
            if family == "robot":
                previous_ok &= a["audit_correct"] == "1"
                current_ok &= b["audit_correct"] == "1"
                permitted = {"audit_correct", "evidence_ids"}
            elif family == "booking" and a["scenario"] == "race":
                permitted = {"gate", "secondary_gate"}
                if sorted((a["gate"], a["secondary_gate"])) != sorted((b["gate"], b["secondary_gate"])):
                    raise ValueError(f"{family}: race invariant changed at {index}")
            else:
                permitted = set()
            if differences - permitted:
                raise ValueError(f"{family}: changes at {index} outside expected fields {differences}")
            totals["paired"] += 1
            totals["previous_passed"] += previous_ok
            totals["current_passed"] += current_ok
            totals["restored"] += current_ok and not previous_ok
            totals["regressed"] += previous_ok and not current_ok
            totals["binary_outcome_changes"] += a["effective"] != b["effective"]
            totals["rows_changed"] += bool(differences)
        if totals["paired"] != 500_000:
            raise ValueError(f"{family}: incomplete set")
    return dict(totals, ordered_input_digest=inputs.hexdigest())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--family", choices=FAMILIES)
    args = p.parse_args()
    families = (args.family,) if args.family else FAMILIES
    results = {f: compare(f, args.before / (f + ".csv.gz"), args.after / (f + ".csv.gz"))
               for f in families}
    args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

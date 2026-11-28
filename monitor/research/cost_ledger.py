"""Paired timings for the retained evidence chain on the same archived decisions."""
import argparse
import json
import math
from pathlib import Path
import statistics
import tempfile
import time

from metabom_monitor import robot
from metabom_monitor.contract import read_ledger, write_ledger


def summarize(samples):
    ordered = sorted(samples)
    return {"p50_ms": round(statistics.median(ordered), 2),
            "p95_ms": round(ordered[math.ceil(.95*len(ordered))-1], 2)}


def trial(directory, batches, keep):
    start = time.perf_counter()
    mismatch = 0
    for ep, events in batches:
        current = events
        if keep:
            path = directory / f"{ep}.jsonl"
            head = write_ledger(path, current)
            current = read_ledger(path, expected_head=head)
        mismatch += sum(item.kind=="observation" and item.phase=="approach" and item.value=="observed"
                        and item.resource_id != current[0].resource_id for item in current)
    return (time.perf_counter()-start)*1000, mismatch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    batches = [(ep,[*robot.contract_events(ep),*robot.retrospective_contract_events(ep)])
               for ep in robot.episode_ids()]
    samples = {False:[],True:[]}
    mismatches = set()
    for n in range(15):
        for keep in [(n%2==0),(n%2!=0)]:
            with tempfile.TemporaryDirectory() as tmp:
                elapsed, mismatch = trial(Path(tmp), batches, keep)
            samples[keep].append(elapsed)
            mismatches.add(mismatch)
    if len(mismatches)!=1:
        raise ValueError("Different replay decisions with archival enabled")
    args.out.write_text(json.dumps({
        "measure":"29 episodes per paired pass, same previously extracted typed events; detection and camera transport excluded",
        "repeat_pairs":15, "episodes":len(batches), "events":sum(len(ev) for ep,ev in batches),
        "in_memory":summarize(samples[False]), "publish_fsync_and_read_back":summarize(samples[True]),
        "paired_overhead":summarize([b-a for a,b in zip(samples[False],samples[True])]),
        "same_number_of_discrepancies_each_run":mismatches.pop(),
        "raw_pairs_ms":list(zip(samples[False],samples[True]))
    },indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    main()

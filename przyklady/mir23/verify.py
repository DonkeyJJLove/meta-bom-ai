"""Replay the public MIR-23/1.1 experiments against the reference evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "code"))
from audit import audit
from controls import controls
from experiments import first_ablation, races, schedules, transfer_matrix, write_json
from followup import run as followup
from m7_comparison import run as native_m7
from proof import formal


def canonical(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def verify(out):
    out.mkdir(parents=True, exist_ok=False)
    first_ablation(out)
    results = {"formal": formal(out), "transfer": transfer_matrix(out, "transfer"),
               "m7": native_m7(out), "reserve": transfer_matrix(out, "reserve"),
               "schedules": schedules(out), "races": races(out), "controls": controls(out),
               "followup": followup(out)}
    reference = json.loads((ROOT / "expected/scientific-digests.json").read_text(encoding='utf-8'))
    # The predecessor belongs to a separate archive. All MIR-23 comparisons are mandatory.
    del reference["baseline.json"]
    for name, expected in reference.items():
        if name == "race_invariants":
            rows = json.loads((out / "races.json").read_text(encoding='utf-8'))
            measured = canonical([(r["kind"], r["different_grants"], sorted(r["outcomes"]),
                                   r["after"]["balances"], len(r["after"]["entries"])) for r in rows])
        elif name == "solver.json":
            measured = canonical(json.loads((out / name).read_text(encoding='utf-8'))["results"])
        else:
            measured = hashlib.sha256((out / name).read_bytes()).hexdigest()
        if measured != expected:
            raise RuntimeError(f"Scientific comparison differs: {name}")
    counts = audit(out)
    if counts != json.loads((ROOT / "expected/recount.json").read_text(encoding='utf-8')):
        raise RuntimeError("Independent recount differs")
    write_json(out / "replay.json", {"comparisons": len(reference), "recount": counts, "results": results})
    print(f"MIR-23/1.1: {len(reference)} comparisons reproduced; independent recount agrees.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", type=Path, required=True, help="new directory for the raw observations")
    verify(cli.parse_args().out)

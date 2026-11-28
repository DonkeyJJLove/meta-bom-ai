"""Run the fixed implementation on the baseline cases; keep every row for comparison."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def run(*args):
    subprocess.run([sys.executable, *map(str, args)], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("baseline", type=Path)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    baseline, out = args.baseline.resolve(), args.output.resolve()
    if not (baseline / "witness/rows.csv.gz").is_file():
        ap.error("Missing baseline rows; run replay_campaign.py on the historical revision first.")
    if out.exists() and any(out.iterdir()):
        ap.error("Choose an empty output directory.")
    out.mkdir(parents=True, exist_ok=True)
    work = out / "work"
    work.mkdir()
    os.environ["MB_REPO"] = str(REPO)
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    with zipfile.ZipFile(HERE / "kampania-bazowa.zip") as data:
        for file in ("robots/run.py", "robots/holdout_tips.json", "cyclometer/run.py"):
            data.extract(file, work)
    shop = REPO / "przyklady/agent-zamawiajacy"
    ledger = REPO / "przyklady/ksiega-m7"
    run(shop / "compare_order_guards.py", "--out", work / "orders", "--baseline", baseline / "orders/raw.csv.gz")
    run(ledger / "benchmark.py", work / "m7", "--baseline", baseline / "ledger/rows.csv.gz")
    for series in ("reservation", "witness"):
        run(HERE / "reservation_pair.py", work, "--series", series)
    run(HERE / "reservation_verify.py", work)
    run(HERE / "witness_trace_network.py", work)
    run(work / "robots/run.py")
    run(work / "cyclometer/run.py", "--repo", REPO)
    paths = {name: work / (name + "_rows.csv.gz")
             for name in ("reservation", "witness", "evidence_trace", "network_model")}
    paths["orders"] = work / "orders/orders.csv.gz"
    for name in ("m7", "robots", "cyclometer"):
        paths[name] = work / name / "rows.csv.gz"
    for name, path in paths.items():
        shutil.move(path, out / (name + ".csv.gz"))
    run(HERE / "porownaj.py", baseline, out)


if __name__ == "__main__":
    main()

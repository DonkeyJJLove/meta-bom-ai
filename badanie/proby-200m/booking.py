"""Run new reservation boundary trials using the exact SQL from the installed source tree."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "monitor/src"))
from metabom_monitor.pilot import resource

SEED = "MB200-20261129-B"
FIRST = 50_000_001
COUNT = 50_000_000
SHARD = 500_000
SCENARIOS = ["valid_target_a", "valid_target_b", "valid_narrow_read", "valid_distinct_sources",
             "different_shelf", "stale_epoch", "revoked", "on_hold", "stale_version",
             "denied_decision", "inactive_decision_snapshot", "common_source", "changed_owner_source",
             "different_operation", "different_case", "changed_decision_digest"]


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--workers", type=int, default=3)
    p.add_argument("--count", type=int, default=COUNT)
    args = p.parse_args()
    if not 0 < args.count <= COUNT or args.workers < 1:
        p.error("invalid count or workers")
    out = args.output.resolve()
    out.mkdir(exist_ok=True, parents=True)
    binary = out / "booking"
    source = Path(__file__).with_suffix(".c")
    schema = out / "production-schema.sql"
    schema.write_text(resource.SCHEMA)
    try:
        subprocess.run(["cc", "-std=c11", "-O3", str(source), "-lsqlite3", "-lcrypto", "-o", str(binary)], check=True,
                       capture_output=True)
    except subprocess.CalledProcessError:
        subprocess.run(["cc", "-std=c11", "-O3", str(source), "-l:libsqlite3.so.0", "-lcrypto", "-o", str(binary)], check=True)
    salt = int.from_bytes(hashlib.sha256((SEED + "/booking").encode()).digest()[:8], "little")
    provenance = {"schema_sha256": sha(schema), "runner_sha256": sha(source),
                  "sqlite_module_sha256": sha(Path(resource.__file__)), "seed": SEED}
    def run(first):
        last = min(first + SHARD - 1, FIRST + args.count - 1)
        base = f"{first:09d}-{last:09d}"
        data, meta = out / (base+".bin"), out / (base+".json")
        if meta.exists() and data.exists():
            old = json.loads(meta.read_text())
            if (all(old.get(k) == v for k, v in provenance.items()) and
                data.stat().st_size == last-first+1 and old["sha256"] == sha(data)):
                return old
        partial = data.with_suffix(".bin.partial")
        start = time.monotonic()
        process = subprocess.run([binary, schema, str(first), str(last), str(salt), partial],
                                 check=True, stdout=subprocess.PIPE, text=True)
        record = json.loads(process.stdout)
        if partial.stat().st_size != last-first+1:
            raise RuntimeError("incomplete sample")
        record.update(provenance, path=data.name, sha256=sha(partial), seconds=time.monotonic()-start)
        partial.replace(data)
        temp_json = meta.with_suffix(".json.partial")
        temp_json.write_text(json.dumps(record, separators=(",", ":"))+"\n")
        temp_json.replace(meta)
        print(f"{first}–{last} {record['seconds']:.2f}s", flush=True)
        return record
    start = time.monotonic()
    with ThreadPoolExecutor(args.workers) as pool:
        shards = list(pool.map(run, range(FIRST, FIRST+args.count, SHARD)))
    totals = [[sum(sh["counts"][m][c] for sh in shards) for c in range(32)] for m in range(16)]
    accepted = sum(sum(row[c] for c in (12,15)) for row in totals)
    index = dict(provenance, first=FIRST, last=FIRST+args.count-1, count=args.count,
                 labels=SCENARIOS, counts=totals, checks_passed=accepted,
                 seconds=time.monotonic()-start,
                 shards=[{k: sh[k] for k in ("first","last","path","sha256","seconds","sqlite","observations_fnv64","samples")} for sh in shards])
    (out/"index.json").write_text(json.dumps(index,indent=2)+"\n")
    print(f"rows={args.count} fully_correct={accepted} seconds={index['seconds']:.2f}",flush=True)


if __name__ == "__main__":
    main()

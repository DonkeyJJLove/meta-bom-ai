"""Compare the independent expected observations to each block of reservation trials."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

FIRST = 50_000_001
MASTER = "MB200-20261129-B"
SALT = int.from_bytes(hashlib.sha256((MASTER + "/booking").encode()).digest()[:8], "little")


def reference_sample(i):
    k = i-FIRST
    scene = (k+7)%16
    first = 2*((k*0x2da7bbd5+SALT)%2**30)+1
    yes = scene < 4
    return [i, 101 if yes else 19, i if yes else 0, i if yes else 0, 0, 0,
            int(yes), int(yes), first+int(scene==1), first+int(scene!=1)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    record = json.loads((args.directory/"index.json").read_text())
    shards = record["shards"]
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp)/"reference"
        subprocess.run(["cc","-O3","-std=c11",Path(__file__).with_name("booking_reference.c"),
                        "-o",binary], check=True)
        intervals = "".join(f"{s['first']} {s['last']} {SALT}\n" for s in shards)
        calculated = subprocess.run([binary], input=intervals, capture_output=True, text=True,
                                    check=True).stdout.splitlines()
    next_id, delta_ok, samples = FIRST, 0, 0
    block_hashes = []
    for s, needed in zip(shards, calculated, strict=True):
        lo, hi = s["first"], s["last"]
        if lo != next_id or hi < lo:
            raise ValueError(f"non-contiguous block starting at {lo}")
        if s["observations_fnv64"] != needed:
            raise ValueError(f"incorrect observation hash in block {lo}")
        if lo != hi and s["samples"] != [reference_sample(lo),reference_sample(hi)]:
            raise ValueError(f"inconsistent observed sample in block {lo}")
        block_hashes.append(needed)
        data = (args.directory/s["path"]).read_bytes()
        if len(data)!=hi-lo+1 or hashlib.sha256(data).hexdigest()!=s["sha256"]:
            raise ValueError(f"file differs at {lo}")
        labels = bytes(15 if (k-FIRST+7)%16 < 4 else 12 for k in range(lo,lo+16))
        if data != (labels*((len(data)+15)//16))[:len(data)]:
            raise ValueError(f"incorrect classification in block {lo}")
        delta_ok += len(data)
        samples += 2 if hi!=lo else 1
        next_id = hi+1
    if delta_ok != record["count"] or delta_ok != record["checks_passed"]:
        raise ValueError("incomplete evaluation")
    result = {"cases":delta_ok, "reconstructed_observation_hashes":len(block_hashes),
              "samples_verified":samples, "rolling_hashes_sha256":hashlib.sha256(
                  "\n".join(block_hashes).encode("ascii")).hexdigest()}
    output = json.dumps(result,indent=2)+"\n"
    if args.output:
        args.output.write_text(output)
    print(output,end="")


if __name__=="__main__":
    main()

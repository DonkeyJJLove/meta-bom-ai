"""Verify all robot response commitments against an independent, vectorized test oracle."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np


def verify_shard(first, last):
    salt = hashlib.sha256(b"MB200-20261129-B/robot").digest()
    mask = (1 << 22) - 1
    multiplier = int.from_bytes(salt[:4], "big") & mask | 1
    addition = int.from_bytes(salt[4:8], "big") & mask
    rank = np.arange(first - 150_000_001, last - 150_000_001 + 1, dtype=np.uint64)
    scene = rank % 16
    key = ((rank // 16) * multiplier + addition) & mask
    # Independent references derived from the 16 declared stimulus conditions.
    # HOLD=0 / ALLOW=1 / DENY=2. A matching wrong observation makes a HOLD latch.
    decision = np.array([1]*4 + [0]*4 + [2, 0, 2, 2] + [0]*4, dtype=np.uint64)[scene]
    reason = np.array([0,0,0,0,1,1,1,1,2,3,4,4,5,6,5,8], dtype=np.uint64)[scene]
    evidence = np.array([7,7,39,7,15,31,7,7,7,7,7,7,3,7,7,7], dtype=np.uint64)[scene]
    status = np.where(scene < 4, 15, 12).astype(np.uint64)
    packed = key | (scene << 22) | (decision << 26) | (reason << 28) | (evidence << 32) | (status << 40)
    return hashlib.sha256(packed.astype("<u8", copy=False).tobytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("index", type=Path)
    args = p.parse_args()
    index = json.loads(args.index.read_text())
    trials = 0
    proofs = set()
    for shard in index["shards"]:
        observed = shard["input_response_sha256"]
        expected = verify_shard(shard["first"], shard["last"])
        if observed != expected or observed in proofs:
            raise ValueError(f"Missing, duplicate, or incorrect response commitment at {shard['first']}")
        proofs.add(observed)
        trials += shard["last"] - shard["first"] + 1
    print(json.dumps({"rows":trials, "distinct_response_hashes":len(proofs),
                      "all_expected_response_hashes_match":True}))


if __name__ == "__main__":
    main()

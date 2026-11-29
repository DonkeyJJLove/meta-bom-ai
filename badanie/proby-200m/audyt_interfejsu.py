"""Check whether positive sampled mass fixtures can complete the released public interfaces."""
import argparse
import hashlib
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "monitor/src"))
import shop_check
from metabom_monitor.pilot import resource
from metabom_monitor.reservation import ReservationMonitor


def shop_positive(directory):
    results = json.loads((directory / "index.json").read_text())
    agent = shop_check.agent
    total = 0
    for shard in results["shards"]:
        samples = (directory / shard["sample"]).read_text().splitlines()
        for i in range(shard["first"], min(shard["last"] + 1,shard["first"] + 16)):
            if (i-1) % 16 >= 6:
                continue
            case = str(i)
            # Recreate the native fixture independently. Read its mandate, catalog, and
            # outcome, then issue the same inputs through a fresh public Python app.
            uri = "file:shop-enroll-qa?mode=memory&cache=shared"
            with closing(agent.connect(":memory:")) as app, closing(sqlite3.connect(uri,uri=True)) as fixture, \
                 closing(sqlite3.connect(uri,uri=True)) as reader:
                agent.initialize(fixture, {"offers":[], "mandates":[]})
                reader.row_factory = sqlite3.Row
                predicted, code = shop_check.check_case(fixture, reader, i)
                if samples[i-shard["first"]] != predicted.rstrip("\n") or code != 15:
                    raise ValueError(f"native sample mismatch at {i}")
                m = dict(reader.execute("SELECT * FROM mandate").fetchone())
                o = dict(reader.execute("SELECT * FROM offers").fetchone())
                expected_row = dict(reader.execute("SELECT * FROM orders").fetchone())
                expected_stock = o["stock"]
                o["stock"] += m["qty"]
                agent.initialize(app, {"offers":[o], "mandates":[m]})
                proposal = agent.propose(app, case)
                decision, reason = agent.checkout(app, case, proposal)
                observed = agent.observe(app,case)
                stock = app.execute("SELECT stock FROM offers WHERE id=?", (o["id"],)).fetchone()[0]
                if ((decision,reason) != ("ALLOW","order_committed") or observed["effect"] != "VERIFIED"
                        or observed["order"] != expected_row or stock != expected_stock):
                    raise ValueError(f"public checkout did not reproduce native effect at {i}")
            total += 1
    return total


def booking_positive(directory):
    index = json.loads((directory / "index.json").read_text())
    salt = int.from_bytes(hashlib.sha256(b"MB200-20261129-B/booking").digest()[:8], "little")
    total = 0
    with tempfile.TemporaryDirectory() as tmp:
        monitor = ReservationMonitor(Path(tmp))
        for shard in index["shards"]:
            with (directory / shard["path"]).open("rb") as data:
                for i in range(shard["first"],min(shard["last"]+1,shard["first"]+16)):
                    code, = data.read(1)
                    rank = i - 50_000_001
                    scene = (rank + 7) % 16
                    if scene >= 4:
                        continue
                    x = (rank * 0x2da7bbd5 + salt) % (1 << 30)
                    a = str(2*x + 1 + int(scene == 1))
                    b = str(2*x + 1 + int(scene != 1))
                    case = op = str(i)
                    owner, adapter = ("owner-alt","adapter-alt") if scene == 3 else ("owner","adapter")
                    if scene == 2:
                        resource.enroll(monitor.native, "other-"+case, b, [b], owner, adapter)
                    resource.enroll(monitor.native,case,a,[a] if scene == 2 else [a,b],owner,adapter)
                    decision = monitor.dispatch(case,op,a)
                    observed = monitor.verify(case,op)
                    if code != 15 or decision["decision"] != "ALLOW" or observed["outcome"] != "VERIFIED":
                        raise ValueError(f"unreachable positive fixture or unverified reservation at {i}")
                    if observed["observed_target"] != a or observed["effect_count_at_snapshot"] != 1:
                        raise ValueError(f"different positive reservation at {i}")
                    total += 1
    return total


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--shop",type=Path)
    p.add_argument("--booking",type=Path)
    args = p.parse_args()
    result = {"sqlite":sqlite3.sqlite_version}
    if args.shop:
        result["shop_approved_via_public_interface"] = shop_positive(args.shop)
    if args.booking:
        result["booking_approved_via_public_interface"] = booking_positive(args.booking)
    if not args.shop and not args.booking:
        p.error("select a domain")
    print(json.dumps(result))


if __name__=="__main__":
    main()

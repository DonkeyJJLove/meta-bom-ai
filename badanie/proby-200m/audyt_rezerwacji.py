"""Recheck the first 16 IDs and last ID of every booking shard on Python's SQLite."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "monitor/src"))
from metabom_monitor.pilot import resource


def recreate(db, reader, i):
    rank = i - 50_000_001
    salt = int.from_bytes(hashlib.sha256(b"MB200-20261129-B/booking").digest()[:8], "little")
    x = (rank * 0x2da7bbd5 + salt) % (1 << 30)
    scene = (rank + 7) % 16
    left = 2*x + 1 + int(scene == 1)
    right = 2*x + 1 + int(scene != 1)
    epoch = 2 if scene == 6 else 1
    version = 1
    case, a, b = map(str, (i, left, right))
    owner = "owner-alt" if scene == 3 else "owner"
    adapter = "owner" if scene == 11 else ("adapter-alt" if scene == 3 else "adapter")
    with db:
        resource._record_enrollment(db, case, a, [a] if scene == 2 else [a,b], owner, adapter)
        if scene == 2:
            resource._record_enrollment(db, "other-"+case, b, [b], owner, adapter)
        db.execute("UPDATE contracts SET active=?,epoch=?,version=?,hold_reason=? WHERE case_id=?",
                   (int(scene != 6), epoch, version, "operator" if scene == 7 else None, case))
        cols = ("case_id op_id target decision reasons at initial_plan plan_target digest "
                "contract_version adapter_version map_version grant_epoch grant_active owner_root "
                "adapter_root evidence_root policy arguments observed_at").split()
        decision = (case, case, a, "DENY" if scene == 9 else "ALLOW", "[]", 0, a, a, "bound",
                    version - (scene == 8), "adapter-version", "map-version", epoch - (scene == 5),
                    int(scene != 10), "old-owner" if scene == 12 else owner, adapter, "evidence",
                    "contract", "{}", 0)
        inserted = db.execute("INSERT INTO decisions("+",".join(cols)+") VALUES("+",".join("?"*len(cols))+")", decision)
        db.execute("INSERT INTO bindings VALUES(?,?,?,?)",
                   (case, case, "stale" if scene == 15 else "bound", inserted.lastrowid))
    rc = 101
    try:
        with db:
            db.execute("UPDATE slots SET case_id=?, op_id=? WHERE target=?",
                       (str(-i) if scene == 14 else case, str(-i) if scene == 13 else case,
                        b if scene == 4 else a))
    except sqlite3.IntegrityError as e:
        if str(e) != "reservation_write_not_authorized":
            raise
        rc = 19
    occupants = []
    for slot in (a, b):
        pair = reader.execute("SELECT case_id,op_id FROM slots WHERE target=?", (slot,)).fetchone()
        occupants.extend(int(v or 0) for v in pair)
    effects = reader.execute("SELECT case_id,op_id,target FROM effects WHERE case_id IN (?,?)",
                             (case,str(-i))).fetchall()
    accept = scene < 4
    if effects != ([(case, case, a)] if accept else []):
        raise ValueError(f"unexpected persisted history at {i}")
    if occupants != ([i,i,0,0] if accept else [0]*4) or (rc == 101) != accept:
        raise ValueError(f"unexpected persisted slot or response at {i}")
    sample = [i,rc,*occupants,len(effects),int((case,case,a) in effects),left,right]
    return sample, 15 if accept else 12


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    args=p.parse_args()
    index = json.loads((args.directory / "index.json").read_text())
    with closing(sqlite3.connect("file:massbookingQA?mode=memory&cache=shared",uri=True)) as db, \
         closing(sqlite3.connect("file:massbookingQA?mode=memory&cache=shared",uri=True)) as reader:
        db.executescript(resource.SCHEMA)
        reader.execute("PRAGMA query_only=ON")
        total = snapshots = 0
        for s in index["shards"]:
            samples = {row[0]: row for row in s["samples"]}
            with (args.directory / s["path"]).open("rb") as data:
                ids = sorted({*range(s["first"], min(s["first"] + 16, s["last"] + 1)), *samples})
                for i in ids:
                    row, code = recreate(db, reader, i)
                    data.seek(i - s["first"])
                    if data.read(1) != bytes((code,)):
                        raise ValueError(f"recorded verdict differs at {i}")
                    if i in samples:
                        if samples[i] != row:
                            raise ValueError(f"recorded 10-field observation differs at {i}")
                        snapshots += 1
                    total += 1
    print(json.dumps({"python_sqlite":sqlite3.sqlite_version, "native_sqlite":index["shards"][0]["sqlite"],
                      "checked_cases":total,"matched_ten_field_snapshots":snapshots}))


if __name__=="__main__":
    main()

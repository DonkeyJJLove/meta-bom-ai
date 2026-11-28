"""Case-scoped gate and polling supervisor for the local prototype."""
import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

from . import resource


SCHEMA = """
CREATE TABLE IF NOT EXISTS claims(
    op TEXT PRIMARY KEY, c TEXT NOT NULL, digest TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS observations(
    seq INTEGER PRIMARY KEY, c TEXT NOT NULL, op TEXT NOT NULL,
    predecessor INTEGER, first_seen REAL NOT NULL, last_seen REAL NOT NULL,
    witness_root TEXT NOT NULL, signature TEXT NOT NULL, payload TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS observation_op ON observations(c,op,seq);
CREATE TABLE IF NOT EXISTS gates(
    c TEXT NOT NULL, op TEXT NOT NULL, reason TEXT NOT NULL,
    since REAL NOT NULL, latched INTEGER NOT NULL,
    PRIMARY KEY(c,op)
);
"""
CRITICAL = {"CONFIRMED_SEMANTIC_EFFECT", "COVERAGE_GAP", "MULTIPLE_EFFECTS", "INCONSISTENT_EVIDENCE"}


class Supervisor:
    """Use a single supervised dispatch path for dependent writes. Reads are separate."""

    def __init__(self, directory):
        root = Path(directory).resolve()
        root.mkdir(exist_ok=True, parents=True)
        self.native = root / "resource.sqlite"
        self.incidents = root / "incidents.sqlite"
        self.ledger = root / "workflow.sqlite"
        if not self.ledger.exists():
            if self.native.exists() or self.incidents.exists():
                raise RuntimeError("Brak księgi nadzoru dla istniejącego zasobu. Odtwórz spójną kopię.")
            resource.setup(self.native)
        elif self.native.is_file():
            resource.setup(self.native, create=False)
        with closing(sqlite3.connect(self.ledger)) as db:
            db.executescript(SCHEMA)

    def gates(self, case_id):
        with closing(sqlite3.connect(self.ledger)) as db:
            db.row_factory = sqlite3.Row
            return [dict(r) for r in db.execute("SELECT * FROM gates WHERE c=? ORDER BY op", (case_id,))]

    def read(self, case_id, target):
        return resource.read_availability(self.native, case_id, target)

    def retire(self, case_id, op_id):
        """Trusted owner closes the case and compensates this exact operation."""
        resource.revoke(self.native, case_id)
        released = resource.release(self.native, case_id, op_id)
        return {"case": case_id, "revoked": True, "released": released,
                "next_step": "New owner act and corrected mapping required for a new case."}

    def dispatch(self, case_id, op_id, target, *, now=None, **arguments):
        # The claim is persisted before send. If the process dies, a new process sees
        # the gate even when transport returned no receipt. No timed auto-retry.
        if not self.native.is_file():
            return {"decision": "HOLD", "reasons": ["RESOURCE_UNAVAILABLE"]}
        when = time.time() if now is None else now
        digest = hashlib.sha256(json.dumps([case_id, target, arguments], sort_keys=True,
                                ensure_ascii=False, allow_nan=False).encode()).hexdigest()
        with closing(sqlite3.connect(self.ledger)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("SELECT c,digest FROM claims WHERE op=?", (op_id,)).fetchone()
            if prior and prior != (case_id, digest):
                return {"decision": "DENY", "reasons": ["OP_CONFLICT"]}
            blocked = db.execute("SELECT 1 FROM gates WHERE c=? LIMIT 1", (case_id,)).fetchone()
            if prior:
                # A replay is read-only and cannot reserve a released slot again.
                return {"decision": "VERIFY", "reasons": ["RECONCILE_BY_OP_ID"]}
            if blocked:
                return {"decision": "HOLD", "reasons": ["UNRESOLVED_DEPENDENCY"]}
            db.execute("INSERT INTO claims VALUES(?,?,?)", (op_id, case_id, digest))
            db.execute("INSERT INTO gates VALUES(?,?,?, ?,0)", (case_id, op_id, "AWAIT_EVIDENCE", when))
        return self._submit_native(case_id, op_id, target, **arguments)

    def _submit_native(self, case_id, op_id, target, **arguments):
        return resource.submit(self.native, case_id, op_id, target, **arguments)

    def verify(self, case_id, op_id, *, now=None, online=True, export_ok=True, journal_complete=True):
        # Serialize decisions about this ledger so a stale observer cannot clear a
        # gate after a newer observer has escalated it. Child never writes this ledger.
        with closing(sqlite3.connect(self.ledger, timeout=10)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            options = dict(now=now, online=online, export_ok=export_ok, journal_complete=journal_complete)
            argv = [sys.executable, str(Path(__file__).with_name("witness_worker.py")),
                    str(self.native), str(self.incidents), case_id, op_id, json.dumps(options)]
            try:
                proc = subprocess.run(argv, capture_output=True, text=True, check=True, timeout=6)
                view = json.loads(proc.stdout)
            except (OSError, subprocess.SubprocessError, ValueError):
                view = {"outcome": "UNKNOWN", "types": ["OBSERVABILITY_LOSS", "STATUS_UNKNOWN"],
                        "source_error": "WORKER_UNAVAILABLE", "reaction": "HOLD", "incidents": [],
                        "received_at": time.time() if now is None else now}
            kinds = set(view["types"])
            stamp = view["received_at"]
            # Keep verifications (including successful ones) separate from agent receipts.
            # Repeated polls with the same evidence refresh the last-seen time.
            fields = ("expected_target", "observed_target", "effect_count_at_snapshot", "outcome",
                      "effect_presence", "coverage", "predicates", "source_error", "types")
            payload = json.dumps({key: view.get(key) for key in fields}, ensure_ascii=False, sort_keys=True)
            signature = hashlib.sha256(payload.encode()).hexdigest()
            prior = db.execute("SELECT seq,signature FROM observations WHERE c=? AND op=? "
                               "ORDER BY seq DESC LIMIT 1", (case_id, op_id)).fetchone()
            if prior and prior[1] == signature:
                db.execute("UPDATE observations SET last_seen=max(last_seen,?) WHERE seq=?",(stamp, prior[0]))
            else:
                root = "observer-health" if view.get("source_error") else "native-ledger"
                db.execute("INSERT INTO observations(c,op,predecessor,first_seen,last_seen,"
                           "witness_root,signature,payload) VALUES(?,?,?,?,?,?,?,?)",
                           (case_id,op_id,prior[0] if prior else None,stamp,stamp,root,signature,payload))
            if view["reaction"] == "HOLD":
                severe = bool(kinds & CRITICAL)
                reason = ",".join(sorted(kinds)) or view.get("coverage", "AWAIT_EVIDENCE")
                db.execute("""INSERT INTO gates VALUES(?,?,?,?,?)
                            ON CONFLICT(c,op) DO UPDATE SET
                            reason=CASE WHEN gates.latched THEN gates.reason ELSE excluded.reason END,
                            latched=max(gates.latched,excluded.latched)""",
                           (case_id, op_id, reason, stamp, int(severe)))
            else:
                db.execute("DELETE FROM gates WHERE c=? AND op=? AND latched=0", (case_id, op_id))
            gate = db.execute("SELECT since,latched FROM gates WHERE c=? AND op=?",
                              (case_id, op_id)).fetchone()
            view["gate"] = "HOLD" if gate else "CLEAR"
            view["deadline_exceeded"] = bool(gate and stamp - gate[0] >= 5.0)
            return view

    def _poll(self, *, now=None):
        # All native operations including acquisitions with no matching decision are
        # discovered from their own source. These bounded demo tables use a full scan.
        with closing(sqlite3.connect(self.ledger)) as state:
            ids = set(state.execute("SELECT c,op FROM gates UNION SELECT c,op FROM claims"))
        try:
            with closing(sqlite3.connect(self.native.as_uri() + "?mode=ro", uri=True)) as db:
                ids.update(db.execute("SELECT case_id,op_id FROM effects UNION SELECT case_id,op_id FROM decisions"))
            online = True
        except sqlite3.Error:
            online = False
        results = {(case, op): self.verify(case, op, now=now, online=online)
                   for case, op in sorted(ids)}
        return online, results

    def poll(self, *, now=None):
        return self._poll(now=now)[1]

    def reconcile(self, *, now=None):
        """Re-read known operations and discover native effects. Never redeliver a write."""
        online, results = self._poll(now=now)
        return {
            "resource_scan": "COMPLETE" if online else "UNAVAILABLE",
            "operations": [
                {"case": case, "op": op, "gate": result["gate"],
                 "outcome": result["outcome"], "types": result["types"],
                 "deadline_exceeded": result["deadline_exceeded"]}
                for (case, op), result in results.items()
            ],
        }


def main():
    p = argparse.ArgumentParser(description="Odpytuj lokalne źródło zmian i stosuj blokady dotkniętych spraw.")
    p.add_argument("directory")
    p.add_argument("--watch", action="store_true", help="powtarzaj do Ctrl+C")
    p.add_argument("--interval", type=float, default=1)
    args = p.parse_args()
    if args.interval <= 0:
        p.error("interval must be positive")
    supervisor = Supervisor(args.directory)
    while True:
        report = supervisor.poll()
        print(json.dumps([{"case": case, "op": op, "gate": value["gate"],
                           "types": value["types"], "deadline_exceeded": value["deadline_exceeded"]}
                          for (case, op), value in report.items()], ensure_ascii=False), flush=True)
        if not args.watch:
            return
        time.sleep(args.interval)


if __name__ == "__main__":
    main()

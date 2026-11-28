"""Resource-side checks apply even when the local caller bypasses the planner."""
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from metabom_monitor import reservation
from metabom_monitor.pilot import observer, resource


class ResourceBoundaryTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.monitor = reservation.ReservationMonitor(self.root)
        self.db = self.monitor.native
        resource.enroll(self.db, "c", "A", ["A", "B"])

    def write_slot(self, op, target):
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("UPDATE slots SET case_id='c',op_id=? WHERE target=?", (op, target))

    def effect_count(self):
        with closing(sqlite3.connect(self.db)) as db:
            return db.execute("SELECT count(*) FROM effects").fetchone()[0]

    def test_no_binding_rejects_both_targets_with_and_without_witness(self):
        for online in (True, False):
            for target in ("A", "B"):
                op = f"op-{target}-{online}"
                with self.assertRaisesRegex(sqlite3.IntegrityError, "reservation_write_not_authorized"):
                    self.write_slot(op, target)
                v = observer.observe(self.db, self.monitor.incidents, "c", op, online=online)
                self.assertEqual(v["effect_presence"], "NONE_AT_SNAPSHOT" if online else "UNKNOWN")
                self.assertTrue(resource.availability(self.db, target))
        self.assertEqual(self.effect_count(), 0)

    def test_committed_deny_hold_and_revocation_never_authorize_raw_acquisition(self):
        denied = resource.submit(self.db, "c", "wrong", "B")
        self.assertEqual(denied["decision"], "DENY")
        resource.hold(self.db, "c", "witness unavailable")
        self.assertEqual(resource.submit(self.db, "c", "held", "A")["decision"], "HOLD")
        resource.revoke(self.db, "c")
        for op, target in (("wrong", "B"), ("held", "A")):
            with self.assertRaisesRegex(sqlite3.IntegrityError, "reservation_write_not_authorized"):
                self.write_slot(op, target)
        self.assertEqual(self.effect_count(), 0)

    def test_acquisition_history_survives_release_and_replay(self):
        with self.assertRaisesRegex(RuntimeError, "injected failure"):
            resource.submit(self.db, "c", "once", "A", inject_failure=True)
        self.assertIsNone(resource.durable_result(self.db, "c", "once"))
        self.assertEqual(resource.submit(self.db, "c", "once", "A")["decision"], "ALLOW")
        with closing(sqlite3.connect(self.db)) as db:
            for statement in ("UPDATE slots SET case_id=NULL,op_id=NULL WHERE target='A'",
                              "REPLACE INTO slots(target) VALUES ('A')",
                              "REPLACE INTO slots(rowid,target) SELECT rowid,'C' FROM slots WHERE target='A'",
                              "UPDATE slots SET target=NULL WHERE target='A'",
                              "INSERT INTO slots(target) VALUES ('')",
                              "DELETE FROM effects", "UPDATE effects SET target='B'",
                              "INSERT INTO effects VALUES ('c','other','B',1)"):
                with self.assertRaises(sqlite3.IntegrityError), db:
                    db.execute(statement)
        self.assertTrue(resource.release(self.db, "c", "once"))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "reservation_write_not_authorized"):
            self.write_slot("once", "A")
        self.assertTrue(resource.submit(self.db, "c", "once", "A")["replay"])
        self.assertTrue(resource.availability(self.db, "A"))
        self.assertEqual(self.effect_count(), 1)

    def test_second_enrolled_owner_can_acquire_before_original_commit(self):
        self.assertTrue(self.monitor.read("c", "A"))
        resource.enroll(self.db, "other", "A", ["A"])
        self.assertEqual(resource.submit(self.db, "other", "occupy", "A")["decision"], "ALLOW")
        resource.enroll(self.db, "another", "A", ["A"])
        self.assertEqual(self.monitor.dispatch("c", "reserve", "A")["decision"], "DENY")
        self.assertEqual(self.effect_count(), 1)

    def test_reopening_legacy_database_preserves_prior_effect_and_guards_new_writes(self):
        report = reservation.run_demo(self.root)
        historical = report["results"]["external_change"]
        self.assertEqual(historical["outcome"], "CONTRADICTED")
        proof = report["resource_guard"]
        self.assertEqual((proof["result"],proof["slot_owner_after"],proof["effects_after"]),
                         ("BLOCKED", None, 0))
        reopened = reservation.ReservationMonitor(Path(report["database"]).parent)
        self.assertEqual(reopened.verify(historical["case_id"], historical["operation_id"])["outcome"],
                         "CONTRADICTED")
        with closing(sqlite3.connect(reopened.native)) as db, db:
            with self.assertRaisesRegex(sqlite3.IntegrityError, "reservation_write_not_authorized"):
                db.execute("UPDATE slots SET case_id=?,op_id=? WHERE target=?",
                           (historical["case_id"], "again", report["catalogue"]["B"]))

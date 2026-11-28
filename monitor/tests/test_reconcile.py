import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from metabom_monitor.pilot import resource
from metabom_monitor.reservation import ReservationMonitor


class ReconcileTests(unittest.TestCase):
    def test_empty_ledger_reports_whether_native_source_was_read(self):
        with tempfile.TemporaryDirectory() as directory:
            monitor = ReservationMonitor(directory)
            self.assertEqual(monitor.reconcile(), {"resource_scan": "COMPLETE", "operations": []})
            monitor.native.rename(Path(directory) / "disconnected.sqlite")
            self.assertEqual(monitor.reconcile(), {"resource_scan": "UNAVAILABLE", "operations": []})
            self.assertFalse(monitor.native.exists())

    def test_restored_source_resolves_unknown_without_replaying_purchase(self):
        with tempfile.TemporaryDirectory() as directory:
            monitor = ReservationMonitor(directory)
            resource.enroll(monitor.native, "order", "A", ["A", "B"])
            self.assertEqual(monitor.dispatch("order", "one", "A")["decision"], "ALLOW")
            monitor.verify("order", "one", online=False)
            self.assertTrue(monitor.gates("order"))
            for _ in range(2):
                report = monitor.reconcile()
                self.assertEqual(report["resource_scan"], "COMPLETE")
                entry, = report["operations"]
                self.assertEqual((entry["op"], entry["outcome"], entry["gate"]),
                                 ("one", "VERIFIED", "CLEAR"))
            with closing(sqlite3.connect(monitor.native)) as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM effects").fetchone()[0], 1)

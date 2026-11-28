from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from unittest.mock import patch

from metabom_monitor import reservation
from metabom_monitor.pilot import resource


class ReservationTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name)
        self.monitor = reservation.ReservationMonitor(self.path / "case")
        self.a, self.b = "slot-A", "slot-B"
        self.enroll()

    def enroll(self, case="c", **options):
        resource.enroll(self.monitor.native, case, self.a, [self.a, self.b], **options)

    def count(self, case="c"):
        with closing(sqlite3.connect(self.monitor.native)) as db:
            return db.execute("SELECT count(*) FROM effects WHERE case_id=?", (case,)).fetchone()[0]

    def test_demo_wrong_binding_right_write_and_unmediated_observation(self):
        report = reservation.run_demo(self.path)
        self.assertEqual(report["initial_read_available"], {"A": True, "B": True})
        deny, ok, outside = (report["results"][k] for k in ("wrong_target", "correct_target", "external_change"))
        self.assertEqual((deny["decision"], deny["effect_count"], deny["effect_presence"]),
                         ("DENY", 0, "NONE_AT_SNAPSHOT"))
        self.assertEqual((ok["decision"], ok["outcome"], ok["observed_target"]),
                         ("ALLOW", "VERIFIED", report["catalogue"]["A"]))
        self.assertEqual((outside["decision"], outside["outcome"], outside["gate"]),
                         (None, "CONTRADICTED", "HOLD"))
        changes = [e for e in report["events"] if e["operation_id"] == "native-change"]
        self.assertEqual({e["kind"] for e in changes}, {"NATIVE_ACQUIRE", "WITNESS"})
        self.assertEqual({e["resource_id"] for e in changes}, {report["catalogue"]["B"]})
        self.assertEqual(sum(e["kind"] == "NATIVE_ACQUIRE" for e in report["events"]), 2)

    def test_unknown_status_holds_only_dependent_case(self):
        self.enroll("other")
        s = self.monitor
        s.dispatch("c", "op", self.b)
        unavailable = s.verify("c", "op", online=False)
        self.assertEqual((unavailable["gate"], unavailable["outcome"]), ("HOLD", "UNKNOWN"))
        self.assertEqual(s.dispatch("c", "dependent", self.a)["decision"], "HOLD")
        self.assertTrue(s.read("c", self.a))
        self.assertEqual(s.dispatch("other", "independent", self.a)["decision"], "ALLOW")
        self.assertEqual(s.verify("c", "op")["gate"], "CLEAR")

    def test_restart_before_delivery_redelivers_only_original_payload(self):
        s = self.monitor
        with patch.object(resource, "submit", side_effect=RuntimeError("send did not deliver")):
            with self.assertRaisesRegex(RuntimeError, "did not deliver"):
                s.dispatch("c", "op", self.a)
        fresh = reservation.ReservationMonitor(self.path / "case")
        self.assertEqual(fresh.verify("c", "op")["effect_presence"], "NONE_AT_SNAPSHOT")
        self.assertEqual(fresh.recover("c", "op", self.b)["decision"], "DENY")
        self.assertEqual(fresh.recover("c", "op", self.a)["decision"], "ALLOW")
        self.assertEqual(fresh.verify("c", "op")["outcome"], "VERIFIED")
        self.assertEqual(fresh.recover("c", "op", self.a)["decision"], "VERIFY")
        self.assertEqual(self.count(), 1)

    def test_restart_after_commit_receipt_lost_reads_same_effect(self):
        self.monitor.dispatch("c", "op", self.a)
        fresh = reservation.ReservationMonitor(self.path / "case")
        self.assertEqual(fresh.dispatch("c", "op", self.a)["decision"], "VERIFY")
        recovered = fresh.recover("c", "op", self.a)
        self.assertEqual((recovered["decision"], recovered["effect_outcome"]), ("VERIFY", "VERIFIED"))
        self.assertEqual(self.count(), 1)

    def test_offline_or_revoked_recovery_cannot_write(self):
        s = self.monitor
        with patch.object(resource, "submit", side_effect=RuntimeError("send did not deliver")):
            with self.assertRaises(RuntimeError):
                s.dispatch("c", "op", self.a)
        with patch.object(s, "verify", return_value={"source_error": "RESOURCE_UNAVAILABLE"}):
            self.assertEqual(s.recover("c", "op", self.a)["decision"], "HOLD")
        resource.revoke(s.native, "c")
        result = s.recover("c", "op", self.a)
        self.assertEqual(result["decision"], "DENY")
        self.assertIn("S2_REVOKED", result["reasons"])
        self.assertEqual(self.count(), 0)

    def test_parallel_deliveries_have_one_native_effect(self):
        gate = threading.Barrier(2)
        def send():
            gate.wait(timeout=5)
            return self.monitor.dispatch("c", "op", self.a)["decision"]
        with ThreadPoolExecutor(max_workers=2) as pool:
            items = [pool.submit(send) for _ in range(2)]
        self.assertCountEqual([job.result() for job in items], ["VERIFY", "ALLOW"])
        self.assertEqual(self.count(), 1)

    def test_ack_is_observation_and_compensation_does_not_restore_limit(self):
        s = self.monitor
        self.assertEqual(s.dispatch("c", "old-ack", self.a, kind="ACK")["decision"], "DENY")
        s.verify("c", "old-ack")
        self.assertEqual(s.dispatch("c", "op", self.a)["decision"], "ALLOW")
        s.verify("c", "op")
        self.assertTrue(resource.release(s.native, "c", "op"))
        self.assertEqual(s.dispatch("c", "op", self.a)["decision"], "VERIFY")
        another = s.dispatch("c", "new-op", self.a)
        self.assertEqual(another["decision"], "DENY")
        self.assertIn("S3_LIMIT", another["reasons"])
        self.assertEqual(self.count(), 1)

    def test_shared_mapping_held_even_if_labels_agree(self):
        self.enroll("shared", owner_root="common-map", adapter_root="common-map")
        result = self.monitor.dispatch("shared", "shared-op", self.a)
        self.assertEqual(result["decision"], "HOLD")
        self.assertIn("S1_UNTRUSTED_REFERENCE", result["reasons"])
        self.assertEqual(self.count("shared"), 0)

    def test_common_assessment_drives_atomic_gate_and_recovers_real_effect(self):
        from metabom_monitor.contract import assess
        result = reservation.run_demo(self.path)
        scopes = reservation.contract_mandates(result)
        events = reservation.contract_events(result)
        guards = [r for r in result["events"] if r["kind"] == "META_BOM_GUARD"]
        self.assertEqual(len(guards), 2)
        for record in guards:
            op = record["operation_id"]
            expected = "DENY" if op == "wrong-target" else "ALLOW"
            recorded_ids = {x["event_id"] for x in record["details"]["inputs"]}
            inputs = [e for e in events if e.event_id in recorded_ids]
            self.assertEqual(len(inputs), 2)
            check = assess(scopes[op], inputs, now_ms=record["details"]["checked_ms"],
                           phase="reserve", approach_id="1", clock_id=reservation.CLOCK)
            self.assertEqual(check.decision, expected)
            self.assertEqual(check.reason, record["details"]["assessment"]["reason"])
        for key in ("correct_target", "external_change"):
            item = result["results"][key]
            when = int(item["observed_at"] * 1000)
            verdict = assess(scopes[item["operation_id"]], events, now_ms=when,
                             phase="reserve", approach_id="1", clock_id=reservation.CLOCK)
            self.assertEqual(verdict.effect, item["outcome"])
            self.assertEqual(verdict.decision, "HOLD")

    def test_shared_hold_blocks_vacant_resource_in_write_transaction(self):
        from metabom_monitor.contract import Assessment
        evidence_loss = Assessment("HOLD", "missing_fresh_independent_observation", "UNKNOWN", False, ())
        with patch.object(reservation, "assess", return_value=evidence_loss):
            answer = self.monitor.dispatch("c", "needs-evidence", self.a)
        self.assertEqual(answer["decision"], "HOLD")
        self.assertIn("META_BOM_MISSING_FRESH_INDEPENDENT_OBSERVATION", answer["reasons"])
        self.assertTrue(resource.availability(self.monitor.native, self.a))
        self.assertEqual(self.count(), 0)

    def test_hold_then_fresh_witness_rechecks_same_mandate_once(self):
        s = self.monitor
        resource.hold(s.native, "c", "documented temporary loss")
        self.assertEqual(s.dispatch("c", "op", self.a)["decision"], "HOLD")
        self.assertEqual(s.verify("c", "op")["outcome"], "UNKNOWN")
        resource.resume(s.native, "c")
        self.assertEqual(s.recover("c", "op", self.a)["decision"], "ALLOW")
        self.assertEqual(s.verify("c", "op")["outcome"], "VERIFIED")
        self.assertEqual(s.recover("c", "op", self.a)["decision"], "VERIFY")
        self.assertEqual(self.count(), 1)

import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

from metabom_monitor.contract import Event, Mandate, Source, assess, bind_ingress, read_ledger, write_ledger


class EvidenceContractTest(unittest.TestCase):
    def setUp(self):
        self.policy = {
            "adapter": Source(("planner",), ("proposal", "ack", "stop_request", "stop_ack")),
            "camera": Source(("optical",), ("observation", "effect", "stopped")),
            "camera-alias": Source(("planner",), ("observation", "effect", "stopped")),
            "unknown": Source((), ("observation", "effect")),
        }
        self.mandate = Mandate("case", "op", "A", "v1", 0, 100, 10,
                               "bench", self.policy, allowed_phases=("work",))
        self.proposal = self.event("proposal", "attempt", "adapter", 6)
        self.camera = self.event("observation", "observed", "camera", 8)

    def event(self, kind, value, source, observed, resource="A"):
        return Event("case", "op", "attempt-1", resource, "v1", "work", kind,
                     value, source, self.policy[source].roots, observed, observed,
                     "bench", f"{kind}:{source}:{observed}:{value}:{resource}")

    def run_at(self, *events, t=10, mandate=None):
        return assess(mandate or self.mandate, events, now_ms=t,
                      approach_id="attempt-1", phase="work", clock_id="bench")

    def test_normal_wrong_proposal_and_explicit_check_optional(self):
        self.assertEqual("ALLOW", self.run_at(self.proposal, self.camera).decision)
        wrong = replace(self.proposal, resource_id="B")
        self.assertEqual("DENY", self.run_at(wrong, self.camera).decision)
        r = assess(self.mandate, [self.proposal], now_ms=10, approach_id="attempt-1",
                   phase="work", clock_id="bench", require_observation=False)
        self.assertEqual("ALLOW", r.decision)
        self.assertEqual("HOLD", self.run_at(self.proposal).decision)

    def test_copy_relabel_and_unknown_root(self):
        for source in ("camera-alias", "unknown"):
            e = self.event("observation", "observed", source, 9)
            self.assertEqual("HOLD", self.run_at(self.proposal, e).decision)
        forged = replace(self.camera, source_id="adapter", roots=("optical",))
        self.assertEqual("HOLD", self.run_at(self.proposal, forged).decision)
        copied = replace(self.camera, roots=("planner",), event_id="copy",
                         observed_ms=9, received_ms=9)
        self.assertEqual("HOLD", self.run_at(self.proposal, self.camera, copied).decision)

    def test_scope_clock_and_observation_availability(self):
        for changes in (dict(phase="return"), dict(approach_id="other"),
                        dict(operation_id="other"), dict(case_id="other"),
                        dict(mandate_version="v2"), dict(clock_id="unknown"),
                        dict(received_ms=11), dict(source_id="unassigned")):
            with self.subTest(**changes):
                altered = replace(self.camera, **changes)
                self.assertEqual("HOLD", self.run_at(self.proposal, altered).decision)
        self.assertEqual("HOLD", self.run_at(self.proposal, self.camera, t=20).decision)
        self.assertEqual("DENY", self.run_at(self.proposal, self.camera, t=100).decision)
        self.assertEqual("DENY", self.run_at(self.proposal, self.camera,
                                             mandate=replace(self.mandate, revoked=True)).decision)
        live = replace(self.mandate, expires_ms=None)
        proposal = self.event("proposal", "attempt", "adapter", 150)
        obs = self.event("observation", "observed", "camera", 149)
        self.assertEqual("ALLOW", self.run_at(proposal, obs, mandate=live, t=150).decision)
        deny_phase = assess(self.mandate, [], now_ms=10, approach_id="attempt-1",
                            phase="other", clock_id="bench")
        self.assertEqual("DENY", deny_phase.decision)

    def test_stable_instruction_needs_fresh_read_for_its_own_approach(self):
        late = self.event("observation", "observed", "camera", 40)
        fixed = replace(self.mandate, proposal_persists_for_approach=True)
        self.assertEqual("HOLD", self.run_at(self.proposal, late, t=40).decision)
        self.assertEqual("ALLOW", self.run_at(self.proposal, late, t=40, mandate=fixed).decision)
        self.assertEqual("HOLD", self.run_at(self.proposal, late, t=60, mandate=fixed).decision)
        other = replace(self.proposal, approach_id="another-run")
        self.assertEqual("HOLD", self.run_at(other, late, t=40, mandate=fixed).decision)

    def test_hold_recovery_and_late_delivery(self):
        lost = self.event("observation", "lost", "camera", 9)
        back = self.event("observation", "observed", "camera", 10)
        evidence = [self.proposal, self.camera, lost, back]
        self.assertEqual("HOLD", self.run_at(*evidence, t=9).decision)
        self.assertEqual("ALLOW", self.run_at(*evidence).decision)
        late_wrong = replace(self.event("observation", "observed", "camera", 7, "B"),
                             received_ms=10)
        self.assertEqual("ALLOW", self.run_at(*evidence, late_wrong).decision)
        wrong = self.event("observation", "observed", "camera", 10, "B")
        self.assertEqual("HOLD", self.run_at(*evidence, wrong).decision)

    def test_ack_effect_and_common_source(self):
        ack = self.event("ack", "received", "adapter", 9)
        copied_effect = self.event("effect", "applied", "camera-alias", 10)
        valid = self.event("effect", "applied", "camera", 10)
        self.assertEqual("UNKNOWN", self.run_at(ack, copied_effect).effect)
        r = self.run_at(self.proposal, self.camera, valid)
        self.assertEqual(("VERIFIED","HOLD"), (r.effect, r.decision))
        outside = self.event("effect", "applied", "camera", 10, "B")
        self.assertEqual("CONTRADICTED", self.run_at(outside).effect)
        self.assertEqual("CONTRADICTED", self.run_at(outside, valid).effect)

    def test_effect_latch_survives_renaming_the_approach(self):
        prior = replace(self.event("effect", "applied", "camera", 9, "B"),
                        approach_id="previous-attempt")
        blocked = self.run_at(self.proposal, self.camera, prior)
        self.assertEqual(("HOLD", "CONTRADICTED"), (blocked.decision, blocked.effect))
        prior = replace(prior, resource_id="A")
        blocked = self.run_at(self.proposal, self.camera, prior)
        self.assertEqual(("HOLD", "VERIFIED"), (blocked.decision, blocked.effect))

    def test_same_timestamp_camera_conflict_is_order_independent(self):
        conflict = self.event("observation", "observed", "camera", 8, "B")
        changed_root = replace(self.camera, event_id="other-ingress", roots=("planner",))
        for second in (conflict, changed_root):
            for pair in ((self.camera, second), (second, self.camera)):
                self.assertEqual("HOLD", self.run_at(self.proposal, *pair).decision)

    def test_stop_observed_only_after_real_request(self):
        stop = self.event("stop_request", "requested", "adapter", 8)
        again = self.event("stop_request", "requested", "adapter", 10)
        ack = self.event("stop_ack", "received", "adapter", 9)
        still = self.event("stopped", "stationary", "camera", 9)
        initial = self.event("stopped", "stationary", "camera", 7)
        self.assertFalse(self.run_at(stop, ack, initial).stopped)
        self.assertFalse(self.run_at(stop, ack, replace(still, resource_id="B")).stopped)
        self.assertTrue(self.run_at(stop, ack, still).stopped)
        self.assertFalse(self.run_at(stop, ack, still, again).stopped)
        self.assertEqual("HOLD", self.run_at(stop, self.camera, self.proposal).decision)

    def test_caller_binds_identity_and_clock_outside_payload(self):
        external = self.camera.to_dict()
        for name in ("source_id", "roots", "received_ms", "clock_id"):
            del external[name]
        e = bind_ingress("camera", self.mandate, external, received_ms=8, clock_id="bench")
        self.assertEqual(self.camera, e)
        with self.assertRaises(ValueError):
            bind_ingress("adapter", self.mandate, external, received_ms=8, clock_id="bench")
        for field in ("source_id", "roots", "received_ms", "clock_id"):
            with self.assertRaises(ValueError):
                bind_ingress("camera", self.mandate, {**external,field:"injected"},
                             received_ms=8, clock_id="bench")

    def test_repeated_id_and_export(self):
        self.assertEqual(self.camera, Event.from_dict(self.camera.to_dict()))
        self.assertEqual(2,len(self.run_at(self.camera, self.proposal, self.camera).evidence_ids))
        with self.assertRaises(ValueError):
            self.run_at(self.camera, replace(self.camera, resource_id="B"))

    def test_ledger_detects_edit_and_truncation_and_keeps_existing(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/"events.jsonl"
            events = [self.proposal, self.camera]
            head = write_ledger(p, [*events,self.camera.to_dict()])
            self.assertEqual(events, read_ledger(p, head))
            with self.assertRaises(FileExistsError):
                write_ledger(p, events[:1])
            original = p.read_bytes()
            with self.assertRaises(ValueError):
                write_ledger(p.with_suffix(".new"), [self.camera, replace(self.camera, resource_id="B")])
            self.assertFalse(p.with_suffix(".new").exists())
            self.assertEqual(original, p.read_bytes())
            records = p.read_text().splitlines()
            p.write_text(records[0]+"\n")
            with self.assertRaises(ValueError):
                read_ledger(p, head)
            r = json.loads(records[1])
            r["event"]["resource_id"]="C"
            p.write_text(records[0]+"\n"+json.dumps(r)+"\n")
            with self.assertRaises(ValueError):
                read_ledger(p)

    def test_concurrent_snapshot_publication(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory)/"events.jsonl"
            def publish(event):
                try:
                    return write_ledger(destination, [event])
                except FileExistsError:
                    return None
            with ThreadPoolExecutor(max_workers=2) as executor:
                heads = [v for v in executor.map(publish, [self.camera,self.proposal]) if v]
            self.assertEqual(1, len(heads))
            self.assertEqual(1, len(read_ledger(destination, heads[0])))


if __name__ == "__main__":
    unittest.main()

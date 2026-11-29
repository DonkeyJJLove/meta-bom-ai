from dataclasses import replace
import unittest

from metabom_monitor import contract as c
from metabom_monitor.live_guard import assess_grasp, replay_gate


class LiveTargetTest(unittest.TestCase):
    def setUp(self):
        self.policy = c.Mandate("c", "grasp", "A", "v4", 80, 200, 20, "ctrl",
                                {"cmd": c.Source(("planner",), ("proposal",)),
                                 "camera": c.Source(("cam1",), ("observation",)),
                                 "reader": c.Source(("tag",), ("observation",))})
        self.events = [self.event("cmd"), self.event("camera"), self.event("reader")]

    def event(self, source, t=100, resource="A", value=None):
        kind = "proposal" if source == "cmd" else "observation"
        return c.bind_ingress(source, self.policy, {
            "case_id": "c", "operation_id": "grasp", "approach_id": "step-1",
            "resource_id": resource, "mandate_version": "v4", "phase": "approach",
            "kind": kind, "value": value or ("attempt" if kind == "proposal" else "observed"),
            "observed_ms": t, "event_id": f"{source}-{t}-{resource}"},
            received_ms=t, clock_id="ctrl")

    def evaluate(self, args=None, **extra):
        opts = dict(now_ms=110, owner_read_ms=110, clock_id="ctrl",
                    approach_id="step-1", camera_source="camera", witness_source="reader")
        opts.update(extra)
        return assess_grasp(self.policy, self.events if args is None else args, **opts)

    def test_positive_current_owner_and_two_bound_independent_inputs(self):
        result = self.evaluate()
        self.assertEqual((result.decision, result.reason),
                         ("ALLOW", "two_current_independent_target_observations"))
        self.assertEqual(len(result.evidence_ids), 3)

    def test_both_channels_required(self):
        for missing in (1, 2):
            with self.subTest(missing=missing):
                self.assertEqual(self.evaluate(self.events[:missing]+self.events[missing+1:]).decision, "HOLD")

    def test_copy_or_alias_cannot_corroborate(self):
        self.assertEqual(self.evaluate(witness_source="camera").decision, "HOLD")
        for roots in (("cam1",), ("tag", "planner")):
            policy=replace(self.policy, sources={**self.policy.sources,
                           "reader": c.Source(roots, ("observation",))})
            self.assertEqual(assess_grasp(policy,self.events, now_ms=110,owner_read_ms=110,
                             clock_id="ctrl",approach_id="step-1",camera_source="camera",
                             witness_source="reader").decision, "HOLD")

    def test_missing_or_old_owner_and_revocation(self):
        for timestamp in (None, 89, 111):
            self.assertEqual(self.evaluate(owner_read_ms=timestamp).decision, "HOLD")
        self.assertEqual(self.evaluate(clock_id="other").decision, "HOLD")
        self.policy=replace(self.policy,revoked=True)
        self.assertEqual(self.evaluate().decision, "DENY")
        self.policy=None
        self.assertEqual(self.evaluate().decision, "HOLD")

    def test_stale_future_ambiguous_or_wrong_scope(self):
        for bad in (self.event("reader",t=89), self.event("reader",t=111),
                    self.event("reader",value="unknown"),
                    replace(self.events[2], approach_id="other"),
                    replace(self.events[2], mandate_version="v3"),
                    replace(self.events[2], roots=("cam1",))):
            with self.subTest(bad=bad):
                self.assertEqual(self.evaluate(self.events[:2]+[bad]).decision, "HOLD")

    def test_prior_contradiction_stays_latched_across_approaches(self):
        wrong=replace(self.event("reader", t=81, resource="B"), approach_id="step-0")
        unrelated = replace(wrong, event_id="other-operation", operation_id="other")
        other_warning = replace(wrong, event_id="another-warning", approach_id="step-older")
        result = self.evaluate([unrelated, wrong, wrong, *self.events, other_warning])
        reordered = self.evaluate([other_warning, unrelated, wrong, *self.events])
        self.assertEqual(result.evidence_ids, reordered.evidence_ids)
        self.assertIn(other_warning.event_id, result.evidence_ids)
        self.assertEqual((result.decision, result.reason), ("HOLD", "wrong_target_latched"))
        self.assertEqual(result.evidence_ids.count(wrong.event_id), 1)
        self.assertNotIn(unrelated.event_id, result.evidence_ids)
        self.assertTrue(all(e.event_id in result.evidence_ids for e in self.events))

    def test_new_lost_frame_blocks_previous_qualified_target(self):
        self.assertEqual(self.evaluate(self.events+[self.event("camera", t=110,
                                                               value="lost")]).decision, "HOLD")

    def test_conflicting_event_id_holds(self):
        conflict = replace(self.events[1], value="lost")
        result = self.evaluate([*self.events, conflict])
        self.assertEqual((result.decision, result.reason),
                         ("HOLD", "invalid_clock_or_conflicting_evidence"))

    def test_archive_replay_latches_512(self):
        result=replay_gate(512, 120)
        self.assertEqual(result["commit_assessment"]["reason"], "wrong_target_latched")
        self.assertFalse(result["physical_actuation"])

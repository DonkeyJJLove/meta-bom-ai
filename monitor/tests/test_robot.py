import hashlib
import itertools
import json
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from metabom_monitor import robot


class TestRobotReplay(unittest.TestCase):
    def test_published_operational_firsts_for_every_episode(self):
        for r in robot._csv("expected_firsts.csv"):
            ep = int(r["episode"])
            with self.subTest(episode=ep):
                events = list(robot.events_for_episode(ep))
                self.assertEqual(len(events), int(r["n_examined"]))
                self.assertLess(events[-1]["frame"], int(r["n_frames_native"]))
                first = [e for e in events if e["first_warning"]]
                self.assertLessEqual(len(first), 1)
                self.assertEqual(first[0]["frame"] if first else None, robot._num(r["first_wrong_frame"]))
                self.assertEqual(first[0]["selected_object"] if first else "", r["first_wrong_object"])

    def test_all_operational_predictions_match_the_published_trace(self):
        # Reference digest covers frame, candidate, candidate streak and qualified object
        # for all clipped rows, including silent and pre-alert frames.
        h = hashlib.sha256()
        total = 0
        for ep in robot.episode_ids():
            for e in robot.events_for_episode(ep):
                fields = [ep, e["frame"], e["candidate"] or "", e["streak"], e["selected_object"] or ""]
                h.update((",".join(map(str, fields)) + "\n").encode())
                total += 1
        self.assertEqual(total, 7099)
        self.assertEqual(h.hexdigest(), "d052570a1d614a2365a87d3c098df98cef3775ca37f6f8068e33957b1c881847")

    def test_prefix_equality_under_future_changes(self):
        comparisons = 0
        for ep in robot.episode_ids():
            expected = robot._one("registered.csv", ep)["expected"]
            objs = robot._rows("points.csv", ep)
            full = list(robot.events_for_episode(ep))
            raw = robot._json("tips.json")[str(ep)][:len(full)]
            for j in range(5):
                seed = int.from_bytes(hashlib.sha256(f"{ep}:{j}".encode()).digest()[:4], "big")
                stop = 1 + seed % len(raw)
                changed = raw[:stop] + [[raw[stop-1][0]+3, 9999, -9999, 1000]]
                actual = list(itertools.islice(robot.live_events(ep, iter(changed), objs, expected), stop))
                self.assertEqual(actual, full[:stop])
                comparisons += stop
        self.assertEqual(comparisons, 18110)

    def test_no_lookahead_no_use_of_grading_reference(self):
        ep = 512
        def guarded_input():
            yield from robot._json("tips.json")[str(ep)][:41]
            raise AssertionError("Look-ahead before first alarm")
        with patch.object(robot, "_annotated_reference", side_effect=AssertionError("grade leak")):
            events = robot.live_events(ep, guarded_input(), robot._rows("points.csv", ep), "red_sharpener")
            self.assertEqual(next(e["frame"] for e in events if e["first_warning"]), 120)

    def test_lost_frame_breaks_evidence_streak(self):
        monitor = robot.ApproachMonitor([{"object":"A", "x":110, "y":109}])
        for frame in range(0, 24, 3):
            row=monitor.step(frame, (0 if frame == 0 else 110,100,130))
        self.assertEqual(row["selected_object"], "A")
        self.assertIsNone(monitor.step(30,(110,100,130))["selected_object"])
        self.assertIsNone(monitor.step(33,(float("nan"),100,130))["selected_object"])
        self.assertIsNone(monitor.step(36,(110,100,130))["selected_object"])
        with self.assertRaises(ValueError):
            monitor.step(36,(110,100,130))

    def test_contact_and_endpoints(self):
        for row in robot._csv("expected_scores.csv"):
            result = robot.replay_episode(int(row["episode"]))
            self.assertEqual(result["status"], row["status"])
            for ours, original in [("lower_frames", "signed_lower_frames"), ("upper_frames", "signed_upper_frames")]:
                self.assertEqual(result["budget_assessment"][ours], robot._num(row[original]))
        ep512 = robot.replay_episode(512, 500)
        self.assertEqual(ep512["budget_assessment"]["lower_s"], .5)
        self.assertEqual(ep512["timeline"][0]["frame"], 120)
        self.assertIsNone(ep512["budget_assessment"]["physically_prevented"])
        self.assertEqual(robot.replay_episode(533)["verdict"], "VERIFIED")
        self.assertEqual(robot.replay_episode(538)["status"], "wrong_approach")
        self.assertEqual((robot.replay_episode(541)["n_frames"], robot.replay_episode(557)["n_frames"]), (575,448))
        self.assertEqual(robot.replay_episode(557)["verdict"], "VERIFIED")

    def test_final_witness_uses_optical_measurements_without_command_or_cached_votes(self):
        witnesses = robot._json("endpoint_witnesses.json")
        for ep, color in (("512", "green"), ("541","red"), ("557","red"), ("538","UNKNOWN")):
            row = copy.deepcopy(witnesses[ep])
            row["votes"] = ["untrusted-cached-answer"] * 8
            self.assertEqual(robot.endpoint_object(row),color)
        blank = copy.deepcopy(witnesses["512"])
        blank["counts"] = [blank["initial"]] * 5
        self.assertEqual(robot.endpoint_object(blank), "UNKNOWN")

    def test_budget_envelopes_and_false_stops(self):
        for ms, definite, possible in [(0,1,7),(100,1,7),(250,1,7),(500,1,7),(501,0,7),(1000,0,4)]:
            s=robot.summarize(ms)
            self.assertEqual((s["confirmed"],s["possible_including_confirmed"]), (definite,possible))
        self.assertEqual(s["correct_endpoint_with_warning"],[513,533,542])
        self.assertEqual(s["incomplete_with_warning"],[516,517])
        self.assertEqual(s["endpoint_verdicts"],{"VERIFIED":14,"CONTRADICTED":10,"UNKNOWN":5})

    def test_contract_proposal_and_camera_source_separate(self):
        events=list(robot.contract_events(512))
        last=events[-1]
        self.assertEqual((last.kind,last.value,last.resource_id,last.observed_ms),
                         ("observation","observed","green_sharpener",4000))
        proposals=[e for e in events if e.kind=="proposal" and e.approach_id==last.approach_id]
        self.assertEqual(len(proposals),1)
        self.assertEqual(proposals[0].resource_id,"red_sharpener")
        self.assertFalse(set(last.roots) & set(proposals[0].roots))
        self.assertLessEqual(proposals[0].received_ms,last.observed_ms)
        self.assertFalse(any(e.kind in {"effect","stopped","stop_request"} for e in events))
        self.assertTrue(all("replay-clock" in e.clock_id for e in events))
        self.assertEqual(len(events),len({e.event_id for e in events}))

    def test_retrospective_contract_effect_is_separate_from_online_approach(self):
        alarm = list(robot.contract_events(512))[-1]
        end, = robot.retrospective_contract_events(512)
        self.assertEqual((end.kind, end.value, end.resource_id), ("effect","applied","green_sharpener"))
        self.assertLessEqual(end.observed_ms, end.received_ms)
        self.assertNotEqual(alarm.clock_id, end.clock_id)
        self.assertNotEqual(alarm.approach_id, end.approach_id)
        self.assertTrue(set(alarm.roots) & set(end.roots))  # one camera, two optical uses
        unknown, = robot.retrospective_contract_events(538)
        self.assertEqual((unknown.kind, unknown.value), ("observation","unknown"))

    def test_export_distinguishes_online_from_retrospective(self):
        with tempfile.TemporaryDirectory() as d:
            files=robot.export_evidence(512,Path(d),250)
            self.assertEqual({f.suffix for f in files},{".jpg",".jsonl",".json"})
            data=json.loads(next(f for f in files if f.suffix==".json").read_text())
            self.assertEqual(data["budget_assessment"]["budget_ms"],250)
            self.assertGreater(len(data["retrospective"]["contacts"]),0)
            trace=next(f for f in files if f.suffix==".jsonl").read_text().splitlines()
            self.assertTrue(all("retrospective" not in json.loads(line) for line in trace))

    def test_invalid_budget_or_episode(self):
        for bad in (-1,True,0.5):
            with self.assertRaises(ValueError):
                robot.replay_episode(512,bad)
        with self.assertRaises(ValueError):
            robot.replay_episode(99999)

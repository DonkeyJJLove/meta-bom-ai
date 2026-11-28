"""Exercise the command-line workflows a user receives, including anchored test hashes."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from metabom_monitor.cli import main


class OperatorTests(unittest.TestCase):
    def call(self, *args):
        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            rc = main(list(map(str, args)))
        return rc, stream.getvalue()

    def test_demo_bundle_and_tamper_detection(self):
        with tempfile.TemporaryDirectory() as out:
            rc, _ = self.call("demo", "--out", out)
            self.assertEqual(rc, 0)
            root, = Path(out).glob("monitor-*")
            manifest = json.loads((root/"meta-bom.json").read_text("utf-8"))
            self.assertEqual(len(manifest["cases"]), 32)
            self.assertEqual(len(list((root/"traces").glob("*.jsonl"))), 30)
            self.assertTrue((root/"panel.html").is_file())
            rc, msg = self.call("verify", root)
            self.assertEqual(rc, 0, msg)
            data = json.loads((root/"reservation.json").read_text("utf-8"))
            self.assertTrue((root / data["database"]).is_file())
            self.assertFalse(Path(data["database"]).is_absolute())
            self.assertTrue(all((root / path).is_file() for path in data["evidence"].values()))
            (root/"summary.json").write_text("{}", encoding="utf-8")
            rc, msg = self.call("verify", root)
            self.assertEqual(rc, 1)
            self.assertIn("evidence_files/summary.json", json.loads(msg)["differences"])

    def test_operator_budget_roundtrip(self):
        for budget, positive in [(500, True), (501, False)]:
            with self.subTest(budget=budget), tempfile.TemporaryDirectory() as out:
                with contextlib.redirect_stderr(io.StringIO()):
                    rc, text = self.call("replay", 512, "--budget-ms", budget, "--out", out)
                self.assertEqual(rc, 0)
                saved, = Path(out).glob("*/SO101_512_retrospective.json")
                self.assertEqual(json.loads(saved.read_text("utf-8")), json.loads(text))
                self.assertEqual(json.loads(text)["budget_assessment"]["confirmed"], positive)
                self.assertTrue(next(saved.parent.glob("*.jpg")).stat().st_size > 1000)

    def test_frame_knowledge_and_latched_warning(self):
        for frame, warned in [(119,False),(120,True),(135,True)]:
            rc, text = self.call("explain",512,"--frame",frame)
            data=json.loads(text)
            self.assertEqual(rc,0)
            self.assertEqual(data["first_warning_latched"],warned)
            self.assertLessEqual(data["last_sample_used"],frame)
            self.assertEqual(data["semantic_assessment"]["effect"],"UNKNOWN")
            self.assertNotIn("retrospective",data)
            if warned:
                self.assertEqual((data["action"],data["last_sample_used"]),("HOLD",120))

    def test_custom_case_on_cli(self):
        with tempfile.TemporaryDirectory() as store:
            def book(*cmd):
                return json.loads(self.call("booking",store,*cmd)[1])
            book("enroll","moja-sprawa","A","A","B")
            self.assertTrue(book("read","moja-sprawa","B")["available"])
            self.assertEqual(book("reserve","moja-sprawa","op1","B","--plan","A")["decision"],"DENY")
            book("verify","moja-sprawa","op1")
            self.assertEqual(book("reserve","moja-sprawa","op2","A","--plan","A")["decision"],"ALLOW")
            self.assertEqual(book("verify","moja-sprawa","op2")["outcome"],"VERIFIED")

    def test_summary_identifies_additional_possible_separately(self):
        rc, text = self.call("summary", "--budget-ms", 1000)
        result = json.loads(text)
        self.assertEqual((rc,result["confirmed"], len(result["additional_possible_episodes"])), (0,0,4))
        self.assertIsNone(result["physically_prevented"])

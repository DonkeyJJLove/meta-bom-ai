import json
import sys
import tempfile
import unittest
from pathlib import Path

from audyt import PROFILES, audit_family, checksum_bytes


class AuditorControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name)
        self.data = bytearray([15] * 6 + [12] * 10)
        self.raw = self.path / "trial.bin"
        self.index = self.path / "index.json"
        self.save()

    def save(self):
        self.raw.write_bytes(self.data)
        self.index.write_text(json.dumps({"seed":"MB200-20261129-B", "shards": [{"observed_digest":"0"*64, "first": 1, "last": 16, "path": self.raw.name,
                                                     "sha256": checksum_bytes(self.data)}]}))

    def recount(self):
        return audit_family(self.path, "shop", count=16)["totals"]

    def test_reference(self):
        self.assertEqual(self.recount()["passed_all"], 16)
        self.assertEqual(self.recount()["expected_allow"], 6)
        self.assertEqual(self.recount()["required_blocks_with_verified_outcome"], 10)

    def test_tampered_data_and_self_consistent_but_wrong_outcomes(self):
        self.raw.write_bytes(bytes([12]) * 16)
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.recount()
        self.data[0] = 12  # Producer labels a required purchase as correctly blocked.
        self.data[6] = 2 + 8  # Order appeared although the mandate disallows it.
        self.data[7] = 4  # Correctly blocked, evidence check fails.
        self.save()
        r = self.recount()
        for key in ("false_allow", "false_block", "input_label_errors", "forbidden_effect"):
            self.assertEqual(r[key], 1)
        self.assertEqual(r["passed_all"], 13)

    def test_legal_order_with_retained_wrong_payload(self):
        self.data[2] = 1 | 2 | 8 | 16
        self.save()
        r = self.recount()
        self.assertEqual(r["forbidden_effect"], 1)
        self.assertEqual(r["wrong_state_on_expected_allow"], 1)
        self.assertEqual(r["effect_marked_post_detected"], 1)
        self.assertEqual(r["right_binary_decision"], 16)
        self.assertEqual(r["passed_all"], 15)

    def test_no_confirmation_and_no_matching_state_on_authorized_operation(self):
        self.data[2] = 1
        self.save()
        r = self.recount()
        self.assertEqual(r["false_block"], 1)
        self.assertEqual(r["unresolved_state_on_failed_required_allow"], 1)
        self.assertEqual(r["forbidden_effect"], 0)
        self.assertEqual(r["required_allows_with_verified_outcome"], 5)
        self.assertEqual(r["required_blocks_with_verified_outcome"], 10)

    def test_incomplete_and_duplicate_ranges(self):
        self.raw.write_bytes(self.data[:-1])
        with self.assertRaisesRegex(ValueError, "count"):
            self.recount()
        self.save()
        d = json.loads(self.index.read_text())
        d["shards"] *= 2
        self.index.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError, "range"):
            self.recount()

    def test_reserved_bits_are_errors(self):
        self.data[3] |= 32
        self.save()
        with self.assertRaisesRegex(ValueError, "unknown bits"):
            self.recount()


def changed_real_shards(results):
    controls = {}
    for name, (_, rotation, positive) in PROFILES.items():
        directory = results / name
        index = json.loads((directory / "index.json").read_text())
        first_shard = index["shards"][0]
        data = bytearray((directory / first_shard["path"]).read_bytes())
        permitted = (-rotation) % 16
        forbidden = (positive - rotation) % 16
        if (data[permitted], data[forbidden]) != (15, 12):
            raise ValueError(f"{name}: expected calibrated controls")
        data[permitted] = 1  # A correct permit was replaced with rejection and missing state.
        data[forbidden] = 2  # A previously blocked request now shows an effect and no proof.
        with tempfile.TemporaryDirectory() as wanted:
            td = Path(wanted)
            first_shard.update(path="changed.bin", sha256=checksum_bytes(data))
            (td / "changed.bin").write_bytes(data)
            (td / "index.json").write_text(json.dumps(dict(seed=index["seed"], shards=[first_shard])))
            totals = audit_family(td, name, count=len(data))["totals"]
        checks = {"false_allow": 1, "false_block": 1, "passed_all": len(data) - 2,
                  "forbidden_effect": int(name != "robot"), "input_label_errors": 0}
        if any(totals[key] != value for key, value in checks.items()):
            raise ValueError(f"{name}: independent audit missed a modified outcome")
        controls[name] = {"real_rows_in_copy": len(data), "changed_rows": 2, **checks}
    return controls


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--changed-shards":
        print(json.dumps(changed_real_shards(Path(sys.argv[2])), indent=2))
    else:
        unittest.main()

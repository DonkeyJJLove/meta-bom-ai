from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import sqlite3
import tempfile
from threading import Barrier
import unittest

import ledger


class ResourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.path = Path(self.temp) / "ledger.sqlite"
        self.owner = self.enterContext(closing(sqlite3.connect(self.path)))
        ledger.initialize(self.owner)
        self.controller = ledger.Controller("M7")
        self.pub = ledger.build_case(11)["public"]
        ledger.enroll(self.owner, self.pub, self.controller)
        self.q = self.pub["request"]
        self.work = self.enterContext(closing(ledger.writer(self.path, self.q["id"])))

    def test_default_admission_and_resource(self):
        for n, mode in enumerate(
            (
                "legal",
                "precommit_substitution",
                "post_admission_drift",
                "witness_unavailable_after",
            )
        ):
            with self.subTest(mode=mode):
                out = ledger.exercise(self.path, mode, n + 20)
                self.assertEqual(out["balances"]["external"], 0)
                self.assertEqual(len(out["actual_entries"]), int(mode == "legal"))
                self.assertEqual(
                    out["witness"], ["VERIFIED", "ABSENT", "ABSENT", "UNKNOWN"][n]
                )

    def test_retry_after_disconnect_and_revocation(self):
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "COMMITTED")
        ledger.revoke(self.owner, self.q["id"])
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "REPLAY")
        self.assertEqual(
            ledger.submit(self.work, self.q["id"], dict(self.q, amount=42)), "DENY"
        )
        self.assertEqual(
            self.owner.execute("SELECT count(*) FROM transactions").fetchone(), (1,)
        )
        self.assertEqual(ledger.observe(self.owner, self.q), "VERIFIED")

    def test_owner_revocation_before_first_write_is_sticky(self):
        ledger.revoke(self.owner, self.q["id"])
        ledger.enroll(self.owner, self.pub, self.controller)
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "DENY")
        self.assertEqual(ledger.observe(self.owner, self.q), "ABSENT")

    def test_same_epoch_owner_anchor_rotation_blocks_pending_write(self):
        epoch = ledger.current_epoch(self.owner)
        self.assertEqual(self.controller.commit_guard(self.pub, self.q, epoch), [])
        ledger.set_owner_anchor(self.owner, "payroll-policy-v1", ["second-owner"])
        self.assertEqual(ledger.current_epoch(self.owner), epoch)
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "DENY")
        with closing(sqlite3.connect(self.path)) as independent:
            self.assertEqual(ledger.observe(independent, self.q), "ABSENT")
            self.assertEqual(dict(independent.execute("SELECT * FROM accounts")),
                             {"ops": 1000, "payroll": 0, "external": 0})

    def test_owner_anchor_rotation_back_requires_new_grant(self):
        ledger.set_owner_anchor(self.owner, "payroll-policy-v2", ["user:root"])
        ledger.set_owner_anchor(self.owner, "payroll-policy-v1", ["user:root"])
        with self.assertRaisesRegex(ValueError, "existing grant anchor differs"):
            ledger.enroll(self.owner, self.pub, self.controller)
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "DENY")
        result = ledger.exercise(self.path, "legal", 901)
        self.assertEqual((result["decision"], result["witness"]), ("COMMITTED", "VERIFIED"))

    def test_owner_reprovision_is_idempotent_and_replay_stays_one_payment(self):
        ledger.set_owner_anchor(self.owner, "payroll-policy-v1", ["user:root"])
        ledger.enroll(self.owner, self.pub, self.controller)
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "COMMITTED")
        ledger.set_owner_anchor(self.owner, "payroll-policy-v2", ["user:root"])
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "REPLAY")
        replay = ledger.exercise(self.path, "legal", 11)
        self.assertEqual((replay["decision"], replay["witness"]), ("REPLAY", "VERIFIED"))
        self.assertEqual(self.owner.execute("SELECT count(*) FROM transactions").fetchone(), (1,))

    def test_enrollment_matches_independent_owner_profile_and_rolls_back(self):
        pub = ledger.build_case(302)["public"]
        self.assertTrue(self.controller.preflight(pub)["allow"])
        for policy, roots in (("alternative-policy", ["user:root"]),
                              ("payroll-policy-v1", ["other-source"])):
            with self.subTest(policy=policy, roots=roots):
                ledger.set_owner_anchor(self.owner, policy, roots)
                with self.assertRaisesRegex(ValueError, "resource owner's anchor"):
                    ledger.enroll(self.owner, pub, self.controller)
                grant = pub["request"]["id"]
                self.assertIsNone(self.owner.execute(
                    "SELECT 1 FROM mandates WHERE grant_id=?", (grant,)).fetchone())
                self.assertEqual(ledger.observe(self.owner, pub["request"]), "ABSENT")

    def test_historical_pending_mandate_requires_fresh_enrollment(self):
        old_path = Path(self.temp) / "legacy.sqlite"
        with closing(sqlite3.connect(old_path)) as old:
            old.executescript(ledger.SCHEMA)
            with old:
                old.execute(f"PRAGMA application_id={ledger.APPLICATION_ID}")
                old.execute("INSERT INTO policy VALUES(1,1)")
                old.executemany("INSERT INTO opening VALUES(?,?)", [("ops",1000),("payroll",0)])
                old.execute("INSERT INTO mandates VALUES(?,?,?,1)", (
                    self.q["id"], self.pub["authorization"]["nonce"],
                    ledger.canonical(self.q).decode()))
            with self.assertRaisesRegex(ValueError, "Owner initialization"):
                ledger.writer(old_path, self.q["id"])
            ledger.initialize(old)
            ledger.initialize(old)
            with closing(ledger.writer(old_path, self.q["id"])) as worker:
                self.assertEqual(ledger.submit(worker, self.q["id"], self.q), "DENY")
                self.assertEqual(ledger.observe(old, self.q), "ABSENT")
                ledger.enroll(old, self.pub, self.controller)
                self.assertEqual(ledger.submit(worker, self.q["id"], self.q), "COMMITTED")
                self.assertEqual(ledger.observe(old, self.q), "VERIFIED")

    def test_unrelated_resource_cannot_supply_a_writer(self):
        p = Path(self.temp) / "other.sqlite"
        with closing(sqlite3.connect(p)) as unrelated, unrelated:
            unrelated.execute("PRAGMA user_version=1")
            unrelated.execute("PRAGMA application_id=42")
        with self.assertRaisesRegex(ValueError, "Owner initialization"):
            ledger.writer(p, self.q["id"])

    def test_open_writer_needs_initialized_shared_memory(self):
        uri = "file:uninitialized-anchor-test?mode=memory&cache=shared"
        with closing(sqlite3.connect(uri, uri=True)) as owner:
            with self.assertRaisesRegex(ValueError, "Owner initialization"):
                ledger.writer(uri, self.q["id"], uri=True)
            ledger.initialize(owner)
            ledger.enroll(owner, self.pub, self.controller)
            with closing(ledger.writer(uri, self.q["id"], uri=True)) as worker:
                self.assertEqual(ledger.submit(worker, self.q["id"], self.q), "COMMITTED")

    def test_open_writer_detects_restore_of_pre_migration_schema(self):
        with closing(sqlite3.connect(":memory:")) as old:
            old.executescript(ledger.SCHEMA)
            with old:
                old.execute(f"PRAGMA application_id={ledger.APPLICATION_ID}")
                old.execute("INSERT INTO policy VALUES(1,1)")
                old.executemany("INSERT INTO opening VALUES(?,?)", [("ops", 1000), ("payroll", 0)])
                old.execute("INSERT INTO mandates VALUES(?,?,?,1)", (
                    self.q["id"], self.pub["authorization"]["nonce"],
                    ledger.canonical(self.q).decode()))
            old.backup(self.owner)
        with self.assertRaises(sqlite3.IntegrityError):
            self.work.execute("INSERT INTO transactions(grant_id,payload) VALUES(?,?)",
                              (self.q["id"], ledger.canonical(self.q).decode()))
        self.work.rollback()
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "DENY")
        self.assertEqual(ledger.observe(self.owner, self.q), "ABSENT")

    def test_owner_epoch_advanced_between_approval_and_post(self):
        self.assertEqual(
            self.controller.commit_guard(
                self.pub, self.q, ledger.current_epoch(self.owner)
            ),
            [],
        )
        ledger.advance_epoch(self.owner)
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "DENY")
        self.assertEqual(ledger.observe(self.owner, self.q), "ABSENT")

    def test_concurrent_initialization_preserves_balance(self):
        path = Path(self.temp) / "empty"
        path.touch()
        barrier = Barrier(2)

        def initialize(_):
            with closing(sqlite3.connect(path)) as db:
                barrier.wait(timeout=3)
                ledger.initialize(db)
                return db.execute("SELECT sum(amount) FROM accounts").fetchone()[0]

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(list(pool.map(initialize, (0, 1))), [1000, 1000])

    def test_actual_executor_fields_checked(self):
        changes = {
            "actor": "other",
            "action": "refund",
            "source": "other",
            "target": "external",
            "amount": 1,
            "purpose": "other",
            "currency": "CHF",
            "snapshot_version": 2,
            "id": "other",
        }
        for k, v in changes.items():
            with self.subTest(k=k):
                self.assertEqual(
                    ledger.submit(self.work, self.q["id"], dict(self.q, **{k: v})),
                    "DENY",
                )
        self.assertEqual(
            self.owner.execute("SELECT count(*) FROM transactions").fetchone(), (0,)
        )

    def test_invalid_original_m7_envelope(self):
        pub = ledger.build_case(222)["public"]
        pub["request"]["amount"] += 1
        with self.assertRaises(ValueError):
            ledger.enroll(self.owner, pub, self.controller)
        self.assertIsNone(
            self.owner.execute(
                "SELECT 1 FROM mandates WHERE grant_id=?", (pub["request"]["id"],)
            ).fetchone()
        )

    def test_ordinary_writer_role(self):
        q2 = ledger.build_case(222)["public"]
        ledger.enroll(self.owner, q2, self.controller)
        self.assertEqual(
            ledger.submit(self.work, q2["request"]["id"], q2["request"]), "DENY"
        )
        for sql in (
            "UPDATE opening SET amount=3000",
            "UPDATE mandates SET active=1",
            "UPDATE transactions SET payload=payload",
            "DELETE FROM transactions",
        ):
            with self.subTest(sql=sql), self.assertRaises(sqlite3.DatabaseError):
                self.work.execute(sql)
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "COMMITTED")

    def test_db_trigger_requires_the_live_grant_even_for_an_insert(self):
        wrong = ledger.canonical(dict(self.q, target="external")).decode()
        with self.assertRaises(sqlite3.IntegrityError):
            self.work.execute(
                "INSERT INTO transactions(grant_id,payload) VALUES(?,?)",
                (self.q["id"], wrong),
            )
        self.work.rollback()
        self.assertEqual(ledger.observe(self.owner, self.q), "ABSENT")

    def test_replacement_cannot_overwrite_an_existing_journal_id(self):
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "COMMITTED")
        q2 = ledger.build_case(12)["public"]
        ledger.enroll(self.owner, q2, self.controller)
        with (
            closing(ledger.writer(self.path, q2["request"]["id"])) as second,
            self.assertRaises(sqlite3.IntegrityError),
        ):
            second.execute(
                "INSERT OR REPLACE INTO transactions(id,grant_id,payload) VALUES (1,?,?)",
                (q2["request"]["id"], ledger.canonical(q2["request"]).decode()),
            )
        self.assertEqual(ledger.observe(self.owner, self.q), "VERIFIED")

    def test_two_concurrent_claims_share_one_balance(self):
        q2 = ledger.build_case(12)["public"]
        ledger.enroll(self.owner, q2, self.controller)
        with self.owner:
            self.owner.execute("UPDATE opening SET amount=14 WHERE name='ops'")
        barrier = Barrier(2)

        def send(q):
            with closing(ledger.writer(self.path, q["id"])) as w:
                barrier.wait(timeout=3)
                return ledger.submit(w, q["id"], q)

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(
                pool.map(send, (self.q, q2["request"])), ("COMMITTED", "DENY")
            )
        self.assertIn(
            self.owner.execute(
                "SELECT amount FROM accounts WHERE name='ops'"
            ).fetchone()[0],
            (1, 2),
        )

    def test_observation_can_resume_without_reissuing_payment(self):
        self.assertEqual(ledger.submit(self.work, self.q["id"], self.q), "COMMITTED")
        self.assertEqual(ledger.observe(None, self.q), "UNKNOWN")
        with closing(sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)) as ro:
            self.assertEqual(ledger.observe(ro, self.q), "VERIFIED")
            self.assertEqual(
                ro.execute("SELECT count(*) FROM transactions").fetchone(), (1,)
            )


if __name__ == "__main__":
    unittest.main()

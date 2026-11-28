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

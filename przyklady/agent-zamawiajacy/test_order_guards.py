import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

import agent


class StoreBoundary(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name)/"shop.sqlite"
        self.case = "Z-001"
        self.config = json.loads(Path(__file__).with_name("przyklad.json").read_text())
        self.db = agent.connect(self.path)
        self.addCleanup(self.db.close)
        agent.initialize(self.db, self.config)
        self.req = agent.propose(self.db, self.case)

    def test_raw_connection_cannot_insert_unsigned_order(self):
        with closing(sqlite3.connect(self.path)) as writer, writer:
            for sku in ("PAPIER-A4", "PAPIER-A3"):
                with self.subTest(sku=sku), self.assertRaisesRegex(sqlite3.IntegrityError, "order_without_authorization"):
                    writer.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?)",
                                   (self.case, self.req["offer"],"papiernia",sku,2,"PLN",7000))
        self.assertIsNone(agent.order(self.db, self.case))

    def test_committed_row_is_immutable_even_through_a_separate_writer(self):
        self.assertEqual(agent.checkout(self.db, self.case, self.req)[0], "ALLOW")
        statements = (
            "UPDATE orders SET sku='PAPIER-A3'",
            "UPDATE orders SET total=6999",
            "DELETE FROM orders WHERE case_id='Z-001'",
            "INSERT OR REPLACE INTO orders SELECT case_id,offer,seller,'PAPIER-A3',qty,currency,total FROM orders",
            "INSERT OR REPLACE INTO orders(rowid,case_id,offer,seller,sku,qty,currency,total) "
            "SELECT rowid,'other',offer,seller,sku,qty,currency,total FROM orders",
        )
        with closing(sqlite3.connect(self.path)) as writer:
            for stmt in statements:
                with self.subTest(stmt=stmt), self.assertRaisesRegex(sqlite3.IntegrityError, "order_immutable"):
                    with writer:
                        writer.execute(stmt)
        self.assertEqual(agent.checkout(self.db, self.case, self.req)[0], "REPLAY")
        self.assertEqual(agent.observe(self.db, self.case)["effect"], "VERIFIED")
        self.assertEqual(self.db.execute("SELECT stock FROM offers WHERE id=?", (self.req["offer"],)).fetchone()[0], 6)

    def test_migrate_legacy_checkout_without_replaying_stock_debit(self):
        legacy = self.path.with_name("existing.sqlite")
        with closing(sqlite3.connect(legacy)) as old, old:
            old.executescript(agent.SCHEMA)
            old.execute("INSERT INTO mandate VALUES('Z','s','A4',2,'PLN',8000,1)")
            old.execute("INSERT INTO offers VALUES('o','s','A4','PLN',3000,0,6)")
            old.execute("INSERT INTO orders VALUES('Z','o','s','A4',2,'PLN',6000)")
            old.execute("INSERT INTO events VALUES(1,'Z',?,'ALLOW','order_committed','{}','{}')",
                        (json.dumps({"offer":"o","qty":2,"total":6000}),))
        barrier = Barrier(4)
        def reopen(_):
            barrier.wait(timeout=10)
            with closing(agent.connect(legacy)) as migrated:
                return (agent.checkout(migrated,"Z",agent.propose(migrated,"Z"))[0],
                        agent.observe(migrated,"Z")["effect"])
        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(list(pool.map(reopen,range(4))), [("REPLAY","VERIFIED")]*4)
        with closing(sqlite3.connect(legacy)) as read:
            self.assertEqual(read.execute("SELECT stock FROM offers").fetchone(),(6,))
            self.assertEqual(read.execute("SELECT COUNT(*) FROM orders").fetchone(),(1,))
            with self.assertRaisesRegex(sqlite3.IntegrityError,"order_immutable"):
                read.execute("UPDATE orders SET sku='A3'")

    def test_legacy_under_budget_price_drift_or_missing_receipt_is_not_replayed(self):
        for case, receipt, expected in (
            ("changed", {"qty": 2, "offer": "o", "total": 6000}, "CONTRADICTED"),
            ("no-evidence", None, "UNKNOWN"),
        ):
            with self.subTest(case=case):
                legacy = self.path.with_name(case + ".sqlite")
                with closing(sqlite3.connect(legacy)) as old, old:
                    old.executescript(agent.SCHEMA)
                    old.execute("INSERT INTO mandate VALUES(?,'s','A4',2,'PLN',8000,1)", (case,))
                    old.execute("INSERT INTO orders VALUES(?,'o','s','A4',2,'PLN',5900)", (case,))
                    if receipt:
                        old.execute("INSERT INTO events VALUES(1,?,?,'ALLOW','order_committed','{}','{}')",
                                    (case, json.dumps(receipt)))
                with closing(agent.connect(legacy)) as db:
                    self.assertEqual(agent.observe(db, case)["effect"], expected)
                    self.assertEqual(agent.checkout(db, case, agent.propose(db, case)),
                                     ("DENY", "unverified_prior_order"))

    def test_unsupported_or_incomplete_schema_fails_closed(self):
        with closing(sqlite3.connect(self.path)) as native:
            native.execute("PRAGMA user_version=2")
        with self.assertRaisesRegex(ValueError, "Nieobsługiwana wersja"):
            agent.connect(self.path)
        with closing(sqlite3.connect(self.path)) as native:
            native.execute("PRAGMA user_version=1")
            native.execute("DROP TRIGGER orders_immutable_delete")
        with self.assertRaisesRegex(ValueError, "Niekompletny schemat"):
            agent.connect(self.path)

    def test_resource_rejects_wrong_row_even_after_authorization(self):
        with self.db:
            self.db.execute("INSERT INTO events VALUES(1,?,?,'ALLOW','order_committed','{}','{}')",
                            (self.case,json.dumps(self.req)))
        with closing(sqlite3.connect(self.path)) as writer, writer:
            for sku, qty, total in (("PAPIER-A3",2,7000),("PAPIER-A4",3,7000),("PAPIER-A4",2,6999)):
                with self.subTest(sku=sku,qty=qty,total=total), self.assertRaisesRegex(sqlite3.IntegrityError, "order_without_authorization"):
                    writer.execute("INSERT INTO orders VALUES(?,?,?,?,?,?,?)",
                                   (self.case,self.req["offer"],"papiernia",sku,qty,"PLN",total))
        self.assertIsNone(agent.order(self.db,self.case))


if __name__=="__main__":
    unittest.main()

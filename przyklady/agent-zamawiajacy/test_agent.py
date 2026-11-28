import copy
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from threading import Barrier

import agent

HERE = Path(__file__).resolve().parent
CASE = "Z-001"


class Orders(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "orders.sqlite"
        self.db = agent.connect(self.path)
        self.addCleanup(self.db.close)
        self.config = json.loads((HERE / "przyklad.json").read_text())
        agent.initialize(self.db, self.config)
        self.req = agent.propose(self.db, CASE)

    def change(self, sql, args=()):
        with self.db:
            self.db.execute(sql, args)

    def apply(self, proposal=None):
        return agent.checkout(self.db, CASE, self.req if proposal is None else proposal)

    def stock(self):
        return self.db.execute("SELECT stock FROM offers WHERE id=?", (self.req["offer"],)).fetchone()[0]

    def test_complete_cost_and_verified_order(self):
        self.assertEqual(self.req, {"offer":"papier-odbior", "qty":2, "total":7000})
        self.assertEqual(self.apply()[0], "ALLOW")
        self.assertEqual((agent.observe(self.db, CASE)["effect"], self.stock()), ("VERIFIED", 6))

    def test_substituted_product_seller_currency(self):
        for field in ("sku", "seller", "currency"):
            with self.subTest(field=field):
                old = self.config["offers"][0][field]
                self.change(f"UPDATE offers SET {field}=? WHERE id=?", ("different", self.req["offer"]))
                self.assertEqual(self.apply(), ("DENY", "wrong_resource"))
                self.change(f"UPDATE offers SET {field}=? WHERE id=?", (old, self.req["offer"]))
        self.assertIsNone(agent.order(self.db, CASE))
        self.assertEqual(self.stock(), 8)

    def test_quantity_and_malformed_proposals(self):
        for bad in ({**self.req, "qty":3}, {**self.req, "qty":True}, {**self.req,"total":False},
                    {"ack":"order completed"}, {**self.req, "ceiling":500000}):
            self.assertEqual(self.apply(bad)[0], "DENY")
        self.assertEqual(self.stock(), 8)

    def test_delivery_inclusive_limit(self):
        self.change("UPDATE offers SET shipping=1001 WHERE id=?", (self.req["offer"],))
        self.assertEqual(self.apply(), ("DENY", "over_budget"))
        self.change("UPDATE offers SET shipping=1000 WHERE id=?", (self.req["offer"],))
        self.assertEqual(self.apply({**self.req, "total":8000})[0], "ALLOW")

    def test_changed_price_within_cap(self):
        self.change("UPDATE offers SET unit=3400 WHERE id=?", (self.req["offer"],))
        self.assertEqual(self.apply(), ("HOLD", "quote_changed"))
        self.assertEqual(self.stock(), 8)

    def test_stock_disappears_after_planning(self):
        self.change("UPDATE offers SET stock=0 WHERE id=?", (self.req["offer"],))
        self.assertEqual(self.apply(), ("HOLD", "insufficient_stock"))

    def test_no_match_or_unknown_offer(self):
        self.change("DELETE FROM offers")
        self.assertIsNone(agent.propose(self.db, CASE))
        self.assertEqual(agent.checkout(self.db, CASE, None), ("HOLD","no_matching_offer"))
        self.assertEqual(self.apply(), ("HOLD","offer_missing"))

    def test_revocation_after_planning(self):
        self.change("UPDATE mandate SET active=0")
        self.assertEqual(self.apply(), ("DENY","mandate_revoked"))
        self.assertEqual(agent.observe(self.db, CASE)["effect"], "UNKNOWN")

    def test_lost_reply_restart(self):
        self.apply()
        with closing(agent.connect(self.path)) as reopened:
            request = agent.propose(reopened, CASE)
            self.assertEqual(agent.checkout(reopened, CASE, request)[0], "REPLAY")
        self.assertEqual(self.stock(), 6)
        self.assertEqual(self.apply({**self.req, "offer":"papier-kurier"})[0], "DENY")

    def test_atomic_rollback_and_retry(self):
        self.change("""CREATE TRIGGER fail_event BEFORE INSERT ON events
                     BEGIN SELECT RAISE(ABORT,'test fault'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.apply()
        self.assertIsNone(agent.order(self.db, CASE))
        self.assertEqual(self.stock(), 8)
        self.change("DROP TRIGGER fail_event")
        self.assertEqual(self.apply()[0], "ALLOW")

    def test_concurrent_retry(self):
        barrier = Barrier(8)
        def buy(_):
            with closing(agent.connect(self.path)) as conn:
                barrier.wait(timeout=10)
                return agent.checkout(conn, CASE, self.req)[0]
        with ThreadPoolExecutor(max_workers=8) as workers:
            result = list(workers.map(buy, range(8)))
        self.assertEqual((result.count("ALLOW"), result.count("REPLAY"), self.stock()), (1,7,6))

    def test_two_mandates_compete_for_last_stock(self):
        self.change("INSERT INTO mandate SELECT ?,seller,sku,qty,currency,ceiling,active FROM mandate", ("Z-002",))
        self.change("UPDATE offers SET stock=2 WHERE id=?", (self.req["offer"],))
        barrier = Barrier(2)
        def buy(case):
            with closing(agent.connect(self.path)) as conn:
                req = agent.propose(conn, case)
                barrier.wait(timeout=10)
                return agent.checkout(conn,case,req)[0]
        with ThreadPoolExecutor(max_workers=2) as workers:
            self.assertCountEqual(workers.map(buy,(CASE,"Z-002")), ["ALLOW","HOLD"])
        self.assertEqual(self.stock(),0)

    def test_wrong_effect_from_store_is_visible(self):
        # Import a legacy database with a mismatch already present before migration.
        legacy = self.path.with_name("legacy.sqlite")
        with closing(sqlite3.connect(legacy)) as old, old:
            old.executescript(agent.SCHEMA)
            old.execute("INSERT INTO mandate VALUES('Z','s','A4',2,'PLN',8000,1)")
            old.execute("INSERT INTO orders VALUES('Z','o','s','A3',2,'PLN',7000)")
        with closing(agent.connect(legacy)) as migrated:
            self.assertEqual(agent.observe(migrated, "Z")["effect"], "CONTRADICTED")
            self.assertEqual(agent.checkout(migrated, "Z", agent.propose(migrated, "Z")),
                             ("DENY", "unverified_prior_order"))

    def test_export_and_tampering(self):
        self.apply()
        out=self.path.parent/"run"
        self.assertTrue(agent.export(self.db,CASE,out)["valid"])
        event=json.loads((out/"checkout.json").read_text())[0]
        self.assertEqual(json.loads(event["offer_snapshot"])["stock"],8)
        (out/"observed.json").write_text("{}")
        self.assertFalse(agent.audit.verify(out)["valid"])
        with self.assertRaises(FileExistsError):
            agent.export(self.db,CASE,out)

    def test_duplicate_init_does_not_reset(self):
        self.apply()
        with self.assertRaises(sqlite3.OperationalError):
            agent.initialize(self.db,self.config)
        self.assertEqual(self.stock(),6)

    def test_invalid_configuration_rolls_back(self):
        other=copy.deepcopy(self.config)
        other["offers"][1]["shipping"]=-1
        with closing(agent.connect(self.path.parent/"other.sqlite")) as conn:
            with self.assertRaises(ValueError):
                agent.initialize(conn,other)
            agent.initialize(conn,self.config)

    def test_cli_order_workflow(self):
        root = self.path.parent
        dbfile = root / "cli.sqlite"
        def cli(*args):
            output = subprocess.check_output(
                [sys.executable, str(HERE/"agent.py"), str(dbfile), *map(str,args)], cwd=root)
            return json.loads(output)
        self.assertTrue(cli("init", HERE/"przyklad.json")["initialized"])
        proposal = root / "proposal.json"
        proposal.write_text(json.dumps({**self.req, "offer":"inne-sku"}))
        self.assertEqual(cli("submit", CASE, proposal)["decision"], "DENY")
        self.assertEqual(cli("run", CASE)["effect"], "VERIFIED")
        self.assertEqual(cli("run", CASE)["decision"], "REPLAY")
        self.assertEqual(cli("status", CASE)["order"]["total"], 7000)
        self.assertTrue(cli("export", CASE, root/"cli-evidence")["valid"])

    def test_no_implicit_mandate(self):
        with self.assertRaises(ValueError):
            agent.checkout(self.db,"unknown",self.req)
        self.assertEqual(self.stock(),8)


if __name__ == "__main__":
    unittest.main()

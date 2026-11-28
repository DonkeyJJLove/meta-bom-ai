"""Optional browser integration test: compare IndexedDB output with the Python/SQLite agent."""
import argparse
from contextlib import closing
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import sqlite3
from pathlib import Path
from threading import Thread

import agent

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def reference(mode, repeat, change=False):
    cfg = json.loads((HERE / "przyklad.json").read_text())
    with closing(agent.connect(":memory:")) as db:
        agent.initialize(db, cfg)
        req = agent.propose(db, "Z-001")
        if mode == "swap":
            req["offer"] = "inne-sku"
        attempts = []
        for _ in range(repeat):
            attempts.append(agent.checkout(db, "Z-001", req))
        if change:
            try:
                db.execute("UPDATE orders SET sku = 'PAPIER-A3' WHERE case_id = 'Z-001'")
            except sqlite3.IntegrityError as exc:
                assert str(exc) == "order_immutable", str(exc)
            else:
                raise AssertionError("SQLite permitted a change to the committed SKU")
        return attempts, agent.observe(db, "Z-001")


def exercise(url, chromium):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chromium, args=["--no-sandbox"])
        for width in (1280, 390):
            page = browser.new_page(viewport={"width":width,"height":900},accept_downloads=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url + "#zamowienia")
            page.wait_for_selector("#purchaseCount:has-text('0 pozycji')")
            for mode in ("correct","swap","after"):
                page.select_option("#purchaseScenario", mode)
                page.wait_for_selector("#buyNow:enabled")
                for attempt in (1,2):
                    page.click("#buyNow")
                    page.wait_for_function("(n) => document.querySelector('#purchaseTraceCount').textContent === 'Zapisane decyzje: '+n+'.'", arg=attempt)
                    page.wait_for_selector("#buyNow:enabled")
                    packet = json.loads(page.locator("#purchaseProof").text_content())
                    ev = packet["evidence"]
                    digest = sha256(json.dumps(ev, separators=(",",":"), ensure_ascii=False).encode()).hexdigest()
                    assert digest == packet["sha256_compact_json"]
                    expected, observed = reference(mode, attempt)
                    assert [(e["decision"],e["reason"]) for e in ev["events"]] == expected
                    assert ev["orders"] == ([observed["order"]] if observed["order"] else [])
                    assert ev["effect"] == observed["effect"]
                    assert ev["events"][-1]["offer_snapshot"]["sku"] == ("PAPIER-A3" if mode=="swap" else "PAPIER-A4")
                    assert page.locator("#purchaseRows tr").count() == len(ev["orders"])
                    assert page.locator("#purchaseCount").text_content().endswith("8 szt." if mode=="swap" else "6 szt.")
                if mode == "after":
                    for seq in (1, 2):
                        page.click("#changeOrder")
                        page.wait_for_selector("#changeOrder:enabled")
                        result = page.locator("#changeResult").inner_text()
                        assert f"Próba {seq}:" in result and "PAPIER-A4" in result
                        packet = json.loads(page.locator("#purchaseProof").text_content())
                        ev = packet["evidence"]
                        assert len(ev["change_attempts"]) == seq
                        assert ev["change_attempts"][-1] == {
                            "seq": seq, "case_id": "Z-001", "requested_sku": "PAPIER-A3",
                            "decision": "DENY", "reason": "order_immutable", "storage_error": "ConstraintError",
                        }
                        _, observed = reference(mode, 2, change=True)
                        assert ev["orders"] == [observed["order"]]
                        assert ev["effect"] == observed["effect"] == "VERIFIED"
                        assert page.locator("#purchaseCount").text_content().endswith("6 szt.")
                        digest = sha256(json.dumps(ev, separators=(",",":"), ensure_ascii=False).encode()).hexdigest()
                        assert digest == packet["sha256_compact_json"]
                with page.expect_download() as saved:
                    page.click("#saveOrderProof")
                assert json.loads(Path(saved.value.path()).read_text()) == packet
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.click("#toRes")
            page.wait_for_selector("#resRows tr")
            assert "przed aktualizacją" in page.locator("#resRows").inner_text()
            facts = page.locator("#guardFacts dd").all_text_contents()
            assert facts == ["slot-04 / slot-91", "BLOCKED · reservation_write_not_authorized", "Brak rezerwacji", "0"], facts
            page.click("#toOrders")
            page.wait_for_selector("#purchaseTraceCount:has-text('2.')")
            page.click("#newOrderTrial")
            page.wait_for_selector("#purchaseTraceCount:has-text('0.')")
            assert page.locator("#saveOrderProof").is_hidden()
            page.click("#toRobot")
            page.wait_for_selector("#episode")
            assert not errors, errors
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.close()
        browser.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--chromium", required=True)
    cli.add_argument("--url", help="Adres pełnego opublikowanego panelu")
    args = cli.parse_args()
    if args.url:
        exercise(args.url, args.chromium)
    else:
        html = ROOT / "panel/Panel_Meta_BOM_SO101.html"
        exercise(html.as_uri(), args.chromium)
        handler = partial(SimpleHTTPRequestHandler, directory=str(ROOT))
        with ThreadingHTTPServer(("127.0.0.1",0),handler) as server:
            Thread(target=server.serve_forever, daemon=True).start()
            try:
                exercise(f"http://127.0.0.1:{server.server_port}/panel/{html.name}",args.chromium)
            finally:
                server.shutdown()
    print("OK: trzy scenariusze, ponowienia, zgodność z SQLite, odczyt, eksport, reset, nawigacja i dwa ekrany.")

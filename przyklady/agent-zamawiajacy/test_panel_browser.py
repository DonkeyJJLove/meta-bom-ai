"""Optional browser integration test: compare IndexedDB output with the Python/SQLite agent."""
import argparse
from contextlib import closing
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread

import agent

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def reference(mode, repeat):
    cfg = json.loads((HERE / "przyklad.json").read_text())
    with closing(agent.connect(":memory:")) as db:
        agent.initialize(db, cfg)
        req = agent.propose(db, "Z-001")
        if mode == "swap":
            req["offer"] = "inne-sku"
        attempts = []
        for _ in range(repeat):
            attempts.append(agent.checkout(db, "Z-001", req))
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
            for mode in ("correct","swap"):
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
                    assert ev["events"][-1]["offer_snapshot"]["sku"] == ("PAPIER-A4" if mode=="correct" else "PAPIER-A3")
                    assert page.locator("#purchaseRows tr").count() == len(ev["orders"])
                    assert page.locator("#purchaseCount").text_content().endswith("6 szt." if mode=="correct" else "8 szt.")
                with page.expect_download() as saved:
                    page.click("#saveOrderProof")
                assert json.loads(Path(saved.value.path()).read_text()) == packet
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.click("#toRes")
            page.wait_for_selector("#resRows tr")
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
    print("OK: oba scenariusze, ponowienia, zgodność z SQLite, odczyt, eksport, reset, nawigacja i dwa ekrany.")

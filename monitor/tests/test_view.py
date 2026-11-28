"""Offline document uses only embedded resources and keeps input as data."""
import argparse
import json
import sys
from html.parser import HTMLParser
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from metabom_monitor.robot import episode_ids, replay_episode, summarize
from metabom_monitor.reservation import run_demo
from metabom_monitor.view import render_dashboard


class Snapshot(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.inside_data = False
        self.payload = ""

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append((tag, attrs))
        if tag == "script" and attrs.get("id") == "data":
            self.inside_data = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.inside_data = False

    def handle_data(self, data):
        if self.inside_data:
            self.payload += data


class TestOperatorView(unittest.TestCase):
    def test_operator_fields_and_inert_evidence(self):
        sample = replay_episode(512)
        payload = "</script><script>fetch('https://example.invalid')</script>"
        sample["retrospective"]["relation_note"] = payload
        image = files("metabom_monitor.robotdata").joinpath("episode_512.jpg").read_bytes()
        with TemporaryDirectory() as folder:
            html = Path(folder) / "nested" / "index.html"
            render_dashboard([sample], {"results": {}, "events": []}, {512: image}, html)
            parser = Snapshot()
            parser.feed(html.read_text(encoding="utf-8"))
        self.assertEqual(sum(tag == "script" for tag, attrs in parser.tags), 2)
        self.assertFalse(any(attrs.get("src") or attrs.get("href") for _, attrs in parser.tags))
        data = json.loads(parser.payload)
        ep = data["episodes"][0]
        self.assertEqual(ep["alarm"], 120)
        self.assertEqual(ep["lower"], 15)
        self.assertTrue(ep["eligible"])
        self.assertEqual(ep["proof"]["retrospective"]["relation_note"], payload)
        self.assertTrue(data["images"]["512"].startswith("data:image/jpeg;base64,"))

    def test_rejects_ambiguous_inputs(self):
        sample = replay_episode(512)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "result.html"
            for input_rows, images in [([], {}), ([sample, sample], {}), ([sample], {512: b"<svg/>"})]:
                with self.subTest(episodes=len(input_rows)), self.assertRaises(ValueError):
                    render_dashboard(input_rows, {}, images, path)
            self.assertFalse(path.exists())


def exercise_browser(executable):
    """Optional acceptance for a locally installed Playwright + Chromium."""
    from playwright.sync_api import sync_playwright

    episodes = [replay_episode(ep) for ep in episode_ids()]
    resources = files("metabom_monitor.robotdata")
    frames = {}
    for row in episodes:
        ep = row["episode"]
        asset = resources.joinpath(f"episode_{ep}.jpg")
        if asset.is_file():
            frames[ep] = asset.read_bytes()
    with TemporaryDirectory() as temp, sync_playwright() as engine:
        temp = Path(temp)
        target = temp / "monitor.html"
        render_dashboard(episodes, run_demo(temp / "run"), frames, target)
        browser = engine.chromium.launch(executable_path=executable, headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 1024})
        errors, remote = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("request", lambda r: remote.append(r.url) if r.url.startswith(("http:", "https:")) else None)
        page.goto(target.as_uri())
        assert page.locator("#episode option").count() == len(episodes)
        for ms in (0, 1, 100, 250, 500, 501, 1000, 100000):
            result = summarize(ms)
            page.locator("#budget").fill(str(ms))
            assert int(page.locator("#minimum").inner_text()) == result["confirmed"]
            assert int(page.locator("#extra").inner_text()) == len(result["additional_possible_episodes"])
        page.locator("#budget").fill("-1")
        assert page.locator("#invalid").is_visible()
        page.locator("#budget").fill("500")
        for ep in episode_ids():
            page.select_option("#episode", str(ep))
            assert page.locator("#title").inner_text() == f"Epizod {ep}"
            if ep in frames:
                page.locator("#image").evaluate("async img => { await img.decode(); }")
                assert page.locator("#image").is_visible()
            else:
                assert page.locator("#visual").is_hidden()
        page.select_option("#episode", "512")
        disclosure = page.get_by_text("Dowód alarmu", exact=True)
        disclosure.click()
        assert "green_sharpener" in disclosure.locator("..").inner_text()
        page.locator("#toRes").click()
        assert page.locator("#resRows tr").count() == 3
        for case in ("wrong_target", "correct_target", "external_change"):
            page.select_option("#operation", case)
            assert page.locator("#log details").count() > 0
        page.locator("#toRobot").click()
        page.set_viewport_size({"width": 375, "height": 820})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        assert not (errors or remote), (errors, remote)
        browser.close()
        print(f"OK: {len(episodes)} epizodów, {len(frames)} obrazów, 8 budżetów, "
              "3 operacje rezerwacji, dwie szerokości ekranu.")


if __name__ == "__main__":
    if "--browser" in sys.argv:
        ap = argparse.ArgumentParser()
        ap.add_argument("--browser", required=True, help="Ścieżka do programu Chromium")
        exercise_browser(ap.parse_args().browser)
    else:
        unittest.main()

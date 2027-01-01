"""Run an isolated Chromium extension smoke test using a synthetic X page.

Optional: pip install playwright && python -m playwright install chromium
Run from the repo root: python tests/browser_smoke.py
No real social-media account or model provider is contacted.
"""
import socket
import tempfile
import threading
import time
from pathlib import Path

import uvicorn
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
# Direct execution sets sys.path[0] to tests/.
import sys
sys.path.insert(0, str(ROOT))
from jingtu import api
from jingtu.classifier import Classifier
from jingtu.llm import FakeLLM

FIXTURE = """<!doctype html><html><body>
<article><div id="bad" data-testid="tweetText">你是个傻逼</div></article>
<article><div id="good" data-testid="tweetText">今天天气不错</div></article>
</body></html>"""


def run():
    # Never use an existing service or connect to an external model.
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 8000))
    model = FakeLLM([{"labels": ["normal"], "severity": 0.0, "reason": "fixture"}] * 30)
    api._classifier = Classifier(llm=model)
    api._rule_classifier = Classifier()
    server = uvicorn.Server(uvicorn.Config(api.app, host="127.0.0.1", port=8000, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    extension = ROOT / "extension"
    try:
        with tempfile.TemporaryDirectory() as profile, sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                profile, channel="chromium", headless=True,
                args=[f"--disable-extensions-except={extension}", f"--load-extension={extension}"],
            )
            try:
                workers = context.service_workers
                worker = workers[0] if workers else context.wait_for_event("serviceworker", timeout=10000)
                extension_id = worker.url.split("/")[2]
                def route_fixture(route):
                    if route.request.url.startswith("https://x.com/jingtu-smoke") or route.request.url == "https://example.invalid/":
                        route.fulfill(status=200, content_type="text/html; charset=utf-8", body=FIXTURE)
                    elif route.request.url.startswith(("http://127.0.0.1:8000/", "chrome-extension://")):
                        route.continue_()
                    else:
                        route.abort()
                context.route("**/*", route_fixture)
                page = context.new_page()
                page.goto("https://x.com/jingtu-smoke")
                expect(page.locator("#bad")).to_be_visible()
                page.wait_for_timeout(2000)  # Service is intentionally offline.
                expect(page.locator("#bad")).to_be_visible()
                thread.start()
                for _ in range(100):
                    if server.started:
                        break
                    time.sleep(.05)
                assert server.started, "test service did not start"
                expect(page.locator("#bad")).to_be_hidden(timeout=15000)
                expect(page.locator("#good")).to_be_visible()
                assert model.calls == [], "extension must default to offline even with configured model"
                expect(page.locator(".jingtu-reveal")).to_have_count(1)
                page.locator(".jingtu-reveal").click()
                expect(page.locator("#bad")).to_be_visible()
                expect(page.locator(".jingtu-reveal")).to_have_count(0)
                page.evaluate("document.querySelector('#good').textContent = '你是个傻逼'")
                expect(page.locator("#good")).to_be_hidden(timeout=10000)
                worker.evaluate("chrome.storage.sync.set({enabled: false})")
                expect(page.locator("#good")).to_be_visible()
                expect(page.locator("#bad")).to_be_visible()
                expect(page.locator(".jingtu-reveal")).to_have_count(0)
                worker.evaluate("chrome.storage.sync.set({enabled: true, allowLLM: true})")
                page.evaluate("document.querySelector('#good').textContent = '今天天气不错'")
                expect(page.locator("#bad")).to_be_hidden(timeout=10000)
                for _ in range(50):
                    if model.calls:
                        break
                    page.wait_for_timeout(100)
                assert model.calls, "explicit opt-in should enable configured semantic provider"
                expect(page.locator("#good")).to_be_visible()
                popup = context.new_page()
                popup.goto(f"chrome-extension://{extension_id}/popup.html")
                expect(popup.locator("#status")).to_contain_text("本地服务在线")
                expect(popup.locator("#allowLLM")).to_be_checked()
                other = context.new_page()
                other.goto("https://example.invalid/")
                other.wait_for_timeout(1000)
                expect(other.locator("#bad")).to_be_visible()
                expect(other.locator(".jingtu-reveal")).to_have_count(0)
                print("Browser smoke passed: offline recovery, filtering, reveal, changed content, disable/re-enable, explicit model opt-in, popup health, unsupported-site isolation.")
            finally:
                context.close()
    finally:
        if thread.is_alive():
            server.should_exit = True
            thread.join(timeout=10)


if __name__ == "__main__":
    run()

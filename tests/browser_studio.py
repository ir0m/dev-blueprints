"""Smoke test against a copy of Studio and an isolated mock project."""
from pathlib import Path
import json
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def smoke(page, base, app):
    page.set_default_timeout(5000)
    page.goto(base)
    page.locator('[data-theme="forest"]').click()
    page.locator('[data-action="theme"]').click()
    page.get_by_text("反映する", exact=True).click()
    page.locator('[data-action="undo"]').wait_for()
    assert "#2f5d50" in (app / "ui/irom-theme.css").read_text()
    page.locator('[data-action="undo"]').click()
    page.get_by_text("反映する", exact=True).click()
    page.get_by_role("dialog").wait_for(state="hidden")
    assert "#1d3f72" in (app / "ui/irom-theme.css").read_text()
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.evaluate("document.documentElement.scrollWidth <= 390")
    page.select_option("#org", "kmc")
    page.locator('[data-page="templates"]').first.click()
    page.locator('[data-copy="web"]').click()
    page.locator('[name="id"]').fill("web-two")
    page.get_by_role("button", name="保存", exact=True).click()
    page.locator('[data-edit="web-two"]').wait_for()
    state = page.request.get(base + "/api/state").json()
    assert [len(o["templates"]) for o in state["orgs"]] == [3, 4, 3]
    page.locator('[data-page="themes"]').click()
    page.locator('[data-edit="kmc"]').click()
    assert page.locator('[name="light.accent"]').input_value() == "#b82e6a"
    assert page.request.post(base + "/api/catalog", data={}).status == 403


def main():
    with tempfile.TemporaryDirectory() as directory, sync_playwright() as pl:
        copy = Path(directory) / "irom-dev-template"
        copy.mkdir()
        for folder in ("studio", "ui", "templates", "design"):
            shutil.copytree(ROOT / folder, copy / folder)
        for name in (".irom.json", "catalog.json"):
            shutil.copy(ROOT / name, copy)
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        base = f"http://127.0.0.1:{port}"
        server = subprocess.Popen([sys.executable, "-m", "studio", "--port", str(port)], cwd=copy)
        try:
            for _ in range(60):
                try:
                    with urllib.request.urlopen(base + "/api/state") as res:
                        assert json.load(res)["projects"]
                    break
                except OSError:
                    time.sleep(0.05)
            browser = pl.chromium.launch()
            smoke(browser.new_page(), base, copy)
            browser.close()
        finally:
            server.terminate()
            server.wait()
    print("PASS: theme, undo, catalog, organizations, mobile, origin")


if __name__ == "__main__":
    main()

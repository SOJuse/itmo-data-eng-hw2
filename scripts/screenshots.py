# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright"]
# ///
"""Скриншоты консоли RustFS: usage: uv run scripts/screenshots.py <префикс> [страница ...]

страницы: buckets, raw, json, status
"""
import sys

from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:9001/rustfs/console"
PAGES = {
    "buckets": "/browser/",
    "raw": "/browser/?bucket=hh-lake",
    "json": "/browser/?bucket=hh-lake",
    "status": "/status/",
}
# консоль не открывает префикс по URL, в папки проходим кликами
CLICKS = {"raw": ["raw/"], "json": ["raw/", "json/"]}

prefix = sys.argv[1]
wanted = sys.argv[2:] or list(PAGES)

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1400, "height": 850})
    page.goto(BASE + "/auth/login/", wait_until="networkidle")
    page.get_by_placeholder("Please enter account").fill("rustfsadmin")
    page.get_by_placeholder("Please enter key").fill("rustfsadmin")
    page.get_by_role("button", name="Login").click()
    page.wait_for_timeout(3000)
    for name in wanted:
        page.goto(BASE + PAGES[name], wait_until="networkidle")
        page.wait_for_timeout(2500)
        for folder in CLICKS.get(name, []):
            # без кворума папок в списке нет, снимаем то, что показала консоль
            try:
                page.get_by_text(folder, exact=True).click(timeout=5000)
                page.wait_for_timeout(2500)
            except Exception:
                break
        path = f"report/img/{prefix}_{name}.png"
        page.screenshot(path=path, full_page=True)
        print(path)
    browser.close()

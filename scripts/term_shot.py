# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright"]
# ///
"""Скриншот вывода команды в виде окна терминала: usage: uv run scripts/term_shot.py <txt> <png>"""
import html
import sys

from playwright.sync_api import sync_playwright

text = open(sys.argv[1], encoding="utf-8").read().rstrip()
page_html = f"""<html><body style="margin:0;background:#1e1e1e">
<pre style="margin:0;padding:12px 14px;color:#d4d4d4;font:13px Consolas,monospace;white-space:pre-wrap;width:1100px">{html.escape(text)}</pre>
</body></html>"""
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1130, "height": 100})
    page.set_content(page_html)
    page.locator("pre").screenshot(path=sys.argv[2])
    browser.close()
print(sys.argv[2])

"""표지 → ../표지.png(0원). 실행: uv run --with playwright thumb/shot.py"""
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    g = b.new_page(viewport={"width": 1080, "height": 1920})
    g.goto((HERE / "thumb.html").as_uri())
    g.evaluate("document.fonts.ready")
    g.wait_for_timeout(500)
    g.screenshot(path=str(HERE.parent / "표지.png"))
    b.close()

import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

html_path = Path(sys.argv[1]).resolve()
png_path = Path(sys.argv[2]).resolve()
png_path.parent.mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1240, "height": 1754}, device_scale_factor=1)
    page.goto(html_path.as_uri())
    page.wait_for_timeout(400)
    page.screenshot(path=str(png_path), full_page=True)
    browser.close()

from PIL import Image
im = Image.open(png_path)
print(f"rendered {im.width}x{im.height} -> {png_path}")

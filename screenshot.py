from playwright.sync_api import sync_playwright
import sys

url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8900"
output = sys.argv[2] if len(sys.argv) > 2 else "screenshot.png"

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.goto(url)
    page.wait_for_load_state("networkidle")
    page.screenshot(path=output, full_page=True)
    browser.close()
    print(f"Screenshot saved to {output}")

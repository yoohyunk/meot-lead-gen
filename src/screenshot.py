import logging
from playwright.sync_api import sync_playwright

logger = logging.getLogger(__name__)


def capture_screenshot(url: str, width: int = 1280, height: int = 800) -> bytes:
    """
    Capture a screenshot of a webpage using Playwright.
    Returns PNG bytes or None if capture fails.
    """
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": width, "height": height})

            # Navigate with timeout
            page.goto(url, timeout=15000, wait_until="networkidle")

            # Wait a bit for any animations
            page.wait_for_timeout(1000)

            # Capture screenshot
            screenshot = page.screenshot(full_page=False)

            browser.close()
            return screenshot
    except Exception as e:
        logger.warning(f"Screenshot capture failed for {url}: {e}")
        return None

import pytest
from src.screenshot import capture_screenshot


@pytest.mark.skip(reason="Requires Playwright and real browser - run manually")
def test_capture_screenshot_returns_bytes():
    screenshot = capture_screenshot("https://example.com")
    assert screenshot is not None
    assert isinstance(screenshot, bytes)
    assert len(screenshot) > 0

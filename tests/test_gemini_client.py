import pytest
from unittest.mock import Mock, patch


@patch("src.gemini_client.GEMINI_API_KEY", "fake-api-key")
@patch("src.gemini_client.genai")
def test_analyze_design_returns_score_and_issues(mock_genai):
    from src.gemini_client import analyze_design

    mock_model = Mock()
    mock_genai.GenerativeModel.return_value = mock_model
    mock_model.generate_content.return_value = Mock(
        text="Rating: 4/10\nIssues: Outdated layout, poor color scheme, low quality images"
    )

    result = analyze_design(b"fake_screenshot_bytes")

    assert "rating" in result
    assert "issues" in result
    assert "is_outdated" in result

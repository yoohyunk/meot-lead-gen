import pytest
from unittest.mock import patch, Mock


@patch("src.gmail_client.get_credentials")
@patch("src.gmail_client.build")
def test_create_draft_returns_draft_id(mock_build, mock_creds):
    mock_service = Mock()
    mock_build.return_value = mock_service
    mock_service.users().drafts().create().execute.return_value = {"id": "draft123"}

    from src.gmail_client import GmailClient

    client = GmailClient()
    draft_id = client.create_draft(
        to="test@example.com",
        subject="Test Subject",
        body="Test body content",
    )

    assert draft_id == "draft123"

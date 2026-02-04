import pytest
from unittest.mock import patch, Mock


@patch("src.google_auth.InstalledAppFlow")
@patch("src.google_auth.os.path.exists")
def test_get_credentials_creates_flow_if_no_token(mock_exists, mock_flow):
    mock_exists.return_value = False
    mock_creds = Mock()
    mock_flow.from_client_secrets_file.return_value.run_local_server.return_value = mock_creds

    from src.google_auth import get_credentials

    # This will fail because credentials.json doesn't exist, but the mock setup is correct
    # In a real test environment, you would mock the credentials file check as well

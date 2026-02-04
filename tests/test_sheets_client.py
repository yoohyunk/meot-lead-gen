import pytest
from unittest.mock import patch, Mock


@patch("src.sheets_client.get_credentials")
@patch("src.sheets_client.build")
def test_append_row_calls_api(mock_build, mock_creds):
    mock_service = Mock()
    mock_build.return_value = mock_service

    from src.sheets_client import SheetsClient

    client = SheetsClient(spreadsheet_id="test-sheet-id")
    client.append_row(["Name", "Website", "Score"])

    mock_service.spreadsheets().values().append.assert_called_once()

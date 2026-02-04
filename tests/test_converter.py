import pytest
from unittest.mock import patch, Mock
from src.converter import run_converter


@patch("src.converter.update_business_score")
@patch("src.converter.SheetsClient")
@patch("src.converter.GmailClient")
@patch("src.converter.get_mqls_for_outreach")
def test_run_converter_creates_drafts_and_syncs_sheet(
    mock_get_mqls, mock_gmail, mock_sheets, mock_update_score
):
    mock_get_mqls.return_value = [
        {
            "id": 1,
            "yelp_id": "test-1",
            "name": "Test Salon",
            "email": "test@salon.com",
            "contact_method": "email",
            "score": 80,
            "score_breakdown": {"no_contact_form": True},
            "categories": [{"title": "Beauty Salons"}],
        }
    ]

    mock_gmail_instance = Mock()
    mock_gmail.return_value = mock_gmail_instance
    mock_gmail_instance.create_draft.return_value = "draft-123"

    mock_sheets_instance = Mock()
    mock_sheets.return_value = mock_sheets_instance
    mock_sheets_instance.find_row_by_yelp_id.return_value = None

    run_converter(limit=10)

    # Verify draft was created
    mock_gmail_instance.create_draft.assert_called_once()

    # Verify sheet was updated
    mock_sheets_instance.append_row.assert_called()

"""
Integration tests for the lead generation pipeline.
These tests verify the full flow works end-to-end with mocked external services.
"""
import pytest
from unittest.mock import patch, Mock, MagicMock


@patch("src.sourcer.log_run")
@patch("src.sourcer.insert_business")
@patch("src.sourcer.get_business_by_yelp_id")
@patch("src.sourcer.check_recent_run")
@patch("src.sourcer.load_config")
@patch("src.sourcer.YelpClient")
def test_sourcer_to_database_flow(
    mock_yelp, mock_config, mock_check_run, mock_get_biz, mock_insert, mock_log_run
):
    """Test that sourcer fetches businesses and saves to database."""
    from src.sourcer import run_sourcer

    mock_config.return_value = {"schedule": {"sourcer": {"overlap_days": 30}}}
    mock_check_run.return_value = False  # Allow run
    mock_get_biz.return_value = None  # Business doesn't exist

    mock_yelp_instance = Mock()
    mock_yelp.return_value = mock_yelp_instance
    mock_yelp_instance.search_all_businesses.return_value = [
        {"id": "test-business-1", "name": "Test Salon"}
    ]
    mock_yelp_instance.get_business_details.return_value = {
        "id": "test-business-1",
        "name": "Test Salon",
        "categories": [{"title": "Beauty Salons"}],
        "location": {"address1": "123 Main St", "city": "Toronto"},
        "coordinates": {"latitude": 43.6, "longitude": -79.4},
    }
    mock_yelp_instance.get_business_reviews.return_value = []

    mock_insert.return_value = 1  # Return inserted ID

    result = run_sourcer(location="Toronto, ON", category="beautysalons", radius="5000", max_results=1)

    mock_insert.assert_called_once()
    saved_business = mock_insert.call_args[0][0]
    assert saved_business["yelp_id"] == "test-business-1"
    assert saved_business["name"] == "Test Salon"
    assert result == 1


@patch("src.scorer.update_business_contact")
@patch("src.scorer.update_business_score")
@patch("src.scorer.get_unscored_businesses")
@patch("src.scorer.analyze_website")
def test_scorer_analyzes_and_updates(mock_analyze, mock_get_biz, mock_update, mock_update_contact):
    """Test that scorer analyzes websites and updates scores."""
    from src.scorer import run_scorer

    mock_get_biz.return_value = [
        {
            "id": 1,
            "yelp_id": "test-1",
            "name": "Test Salon",
            "website": "https://example.com",
        }
    ]
    mock_analyze.return_value = {
        "score": 40,
        "breakdown": {"no_contact_form": True, "no_email_capture": True},
    }

    run_scorer(batch_size=1, use_gemini=False)

    mock_update.assert_called_once()
    call_kwargs = mock_update.call_args[1]
    assert call_kwargs["business_id"] == 1
    assert call_kwargs["score"] == 40


@patch("src.converter.update_business_score")
@patch("src.converter.SheetsClient")
@patch("src.converter.GmailClient")
@patch("src.converter.get_mqls_for_outreach")
def test_converter_creates_drafts_and_updates_sheet(
    mock_get_mqls, mock_gmail, mock_sheets, mock_update_score
):
    """Test that converter creates Gmail drafts and updates Google Sheet."""
    from src.converter import run_converter

    mock_get_mqls.return_value = [
        {
            "id": 1,
            "yelp_id": "test-1",
            "name": "Test Salon",
            "email": "test@example.com",
            "contact_method": "email",
            "score": 85,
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

    run_converter(limit=1)

    # Verify Gmail draft was created
    mock_gmail_instance.create_draft.assert_called_once()
    call_kwargs = mock_gmail_instance.create_draft.call_args[1]
    assert call_kwargs["to"] == "test@example.com"
    assert "Test Salon" in call_kwargs["subject"]

    # Verify Sheet row was added
    mock_sheets_instance.append_row.assert_called_once()

    # Verify status was updated to SQL
    mock_update_score.assert_called_once()
    assert mock_update_score.call_args[1]["status"] == "sql"


@patch("src.email_generator.get_services")
def test_email_personalization_based_on_issues(mock_services):
    """Test that emails are personalized based on detected issues."""
    from src.email_generator import generate_email

    mock_services.return_value = [
        {"name": "Contact Form", "price": 150, "triggers": ["no_contact_form"]},
        {"name": "Email Collection", "price": 200, "triggers": ["no_email_capture"]},
    ]

    business = {
        "name": "Acme Hair Studio",
        "score_breakdown": {"no_contact_form": True, "no_email_capture": True},
        "categories": [{"title": "Hair Salons"}],
    }

    result = generate_email(business)

    assert "Acme Hair Studio" in result["subject"]
    assert "Acme Hair Studio" in result["body"]
    assert "hair salons" in result["body"].lower()
    # Should mention at least one recommended service
    assert "Contact Form" in result["body"] or "Email Collection" in result["body"]

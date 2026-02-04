import pytest
from unittest.mock import patch, Mock
from src.scorer import score_business, run_scorer
from src.db import init_db, get_connection
from src.models import insert_business, get_business_by_yelp_id


@pytest.fixture(autouse=True)
def setup_db():
    init_db()
    yield
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM businesses WHERE yelp_id LIKE 'test-%'")
    conn.commit()
    conn.close()


def test_score_business_no_website_gets_100():
    result = score_business({"id": 1, "website": None, "name": "Test"}, use_gemini=False)
    assert result["score"] == 100
    assert result["breakdown"]["no_website"] is True


@patch("src.scorer.analyze_website")
def test_score_business_with_website_uses_analyzer(mock_analyze):
    mock_analyze.return_value = {
        "score": 35,
        "breakdown": {"no_https": True, "no_contact_form": True},
    }

    result = score_business({"id": 1, "website": "http://example.com", "name": "Test"}, use_gemini=False)

    assert result["score"] == 35
    mock_analyze.assert_called_once()


@patch("src.scorer.score_business")
def test_run_scorer_updates_database(mock_score):
    # Insert test business
    insert_business({
        "yelp_id": "test-scorer-1",
        "name": "Test Biz",
        "address": "123 Test St",
        "city": "Toronto",
        "lat": 43.65,
        "lng": -79.38,
        "website": None,
        "phone": "+14165551234",
        "rating": 4.0,
        "review_count": 10,
        "reviews": [],
        "photos": [],
        "categories": [],
    })

    mock_score.return_value = {
        "score": 100,
        "breakdown": {"no_website": True},
        "status": "mql",
        "contact_info": {},
    }

    run_scorer(use_gemini=False)

    biz = get_business_by_yelp_id("test-scorer-1")
    assert biz["score"] == 100
    assert biz["status"] == "mql"

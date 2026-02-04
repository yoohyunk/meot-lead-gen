import pytest
from unittest.mock import Mock, patch
from src.sourcer import run_sourcer
from src.db import init_db, get_connection


@pytest.fixture(autouse=True)
def setup_db():
    init_db()
    yield
    # Cleanup
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM businesses WHERE yelp_id LIKE 'test-%'")
    cursor.execute("DELETE FROM run_logs WHERE location = 'Test City'")
    conn.commit()
    conn.close()


@patch("src.sourcer.YelpClient")
def test_run_sourcer_saves_businesses(mock_client_class):
    mock_client = Mock()
    mock_client_class.return_value = mock_client

    mock_client.search_all_businesses.return_value = [
        {
            "id": "test-biz-1",
            "name": "Test Salon",
            "location": {"address1": "123 Main", "city": "Test City"},
            "coordinates": {"latitude": 43.65, "longitude": -79.38},
            "phone": "+14165551234",
            "rating": 4.5,
            "review_count": 50,
            "categories": [{"alias": "beautysalons"}],
        }
    ]
    mock_client.get_business_details.return_value = {
        "id": "test-biz-1",
        "name": "Test Salon",
        "url": "https://yelp.com/biz/test",
        "location": {"address1": "123 Main", "city": "Test City"},
        "coordinates": {"latitude": 43.65, "longitude": -79.38},
        "phone": "+14165551234",
        "rating": 4.5,
        "review_count": 50,
        "categories": [{"alias": "beautysalons"}],
        "photos": [],
    }
    mock_client.get_business_reviews.return_value = []

    count = run_sourcer("Test City", "beautysalons", "5000")

    assert count == 1

    # Verify saved
    from src.models import get_business_by_yelp_id
    biz = get_business_by_yelp_id("test-biz-1")
    assert biz is not None
    assert biz["name"] == "Test Salon"

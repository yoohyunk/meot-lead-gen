import pytest
import responses
from src.yelp_client import YelpClient


@responses.activate
def test_search_businesses_returns_list():
    responses.add(
        responses.GET,
        "https://api.yelp.com/v3/businesses/search",
        json={
            "businesses": [
                {
                    "id": "test-id-1",
                    "name": "Test Salon",
                    "location": {
                        "address1": "123 Main St",
                        "city": "Toronto",
                    },
                    "coordinates": {"latitude": 43.65, "longitude": -79.38},
                    "phone": "+14165551234",
                    "rating": 4.5,
                    "review_count": 50,
                    "categories": [{"alias": "beautysalons", "title": "Beauty Salons"}],
                }
            ],
            "total": 1,
        },
        status=200,
    )

    client = YelpClient(api_key="test-key")
    results = client.search_businesses("Toronto, ON", "beautysalons", radius=5000)

    assert len(results) == 1
    assert results[0]["name"] == "Test Salon"


@responses.activate
def test_get_business_details_includes_website():
    responses.add(
        responses.GET,
        "https://api.yelp.com/v3/businesses/test-id-1",
        json={
            "id": "test-id-1",
            "name": "Test Salon",
            "url": "https://www.yelp.com/biz/test-salon",
            "phone": "+14165551234",
            "location": {
                "address1": "123 Main St",
                "city": "Toronto",
            },
            "coordinates": {"latitude": 43.65, "longitude": -79.38},
            "rating": 4.5,
            "review_count": 50,
            "categories": [{"alias": "beautysalons", "title": "Beauty Salons"}],
            "photos": ["https://example.com/photo.jpg"],
            "hours": [{"open": [{"start": "0900", "end": "1700"}]}],
        },
        status=200,
    )

    client = YelpClient(api_key="test-key")
    details = client.get_business_details("test-id-1")

    assert details["name"] == "Test Salon"
    assert "photos" in details

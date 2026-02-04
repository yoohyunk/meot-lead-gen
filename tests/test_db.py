import pytest
from src.db import get_connection, init_db


def test_get_connection_returns_valid_connection():
    conn = get_connection()
    assert conn is not None
    cursor = conn.cursor()
    cursor.execute("SELECT 1")
    result = cursor.fetchone()
    assert result[0] == 1
    conn.close()


def test_init_db_creates_tables():
    init_db()
    conn = get_connection()
    cursor = conn.cursor()

    # Check businesses table exists
    cursor.execute("""
        SELECT EXISTS (
            SELECT FROM information_schema.tables
            WHERE table_name = 'businesses'
        )
    """)
    assert cursor.fetchone()[0] is True

    # Check run_logs table exists
    cursor.execute("""
        SELECT EXISTS (
            SELECT FROM information_schema.tables
            WHERE table_name = 'run_logs'
        )
    """)
    assert cursor.fetchone()[0] is True

    # Check outreach table exists
    cursor.execute("""
        SELECT EXISTS (
            SELECT FROM information_schema.tables
            WHERE table_name = 'outreach'
        )
    """)
    assert cursor.fetchone()[0] is True

    conn.close()


def test_insert_and_fetch_business():
    from src.models import insert_business, get_business_by_yelp_id

    init_db()

    business_data = {
        "yelp_id": "test-business-123",
        "name": "Test Salon",
        "address": "123 Main St",
        "city": "Toronto",
        "lat": 43.6532,
        "lng": -79.3832,
        "website": "https://testsalon.com",
        "phone": "+14165551234",
        "rating": 4.5,
        "review_count": 50,
        "reviews": [{"text": "Great service!"}],
        "photos": ["https://example.com/photo.jpg"],
        "categories": [{"alias": "beautysalons", "title": "Beauty Salons"}],
    }

    insert_business(business_data)

    fetched = get_business_by_yelp_id("test-business-123")
    assert fetched is not None
    assert fetched["name"] == "Test Salon"
    assert fetched["status"] == "non_lead"

    # Cleanup
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM businesses WHERE yelp_id = 'test-business-123'")
    conn.commit()
    conn.close()

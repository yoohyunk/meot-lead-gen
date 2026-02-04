# MEOT Lead Generation System - Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build an automated lead generation system that sources businesses from Yelp, scores them based on website quality, and prepares personalized outreach via Gmail drafts with Google Sheets tracking.

**Architecture:** Three Python scripts (sourcer, scorer, converter) sharing a Postgres database. Sourcer and Scorer run on a daily schedule via Docker; Converter runs manually. All Google APIs (Gmail, Sheets, Gemini) use a single Cloud project.

**Tech Stack:** Python 3.11+, Postgres 15 (Docker), Yelp Fusion API, Google APIs (Gmail, Sheets, Gemini), requests, BeautifulSoup, Playwright (screenshots)

---

## Task 1: Project Setup

**Files:**
- Create: `docker-compose.yml`
- Create: `requirements.txt`
- Create: `src/__init__.py`
- Create: `tests/__init__.py`
- Create: `.env.example`
- Create: `.gitignore`

**Step 1: Create .gitignore**

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
.venv/
venv/
env/

# Environment
.env
credentials.json
token.json

# IDE
.idea/
.vscode/
*.swp

# Data
*.db
*.sqlite

# Screenshots
screenshots/
```

**Step 2: Create docker-compose.yml**

```yaml
version: '3.8'

services:
  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: meot
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-meotdev}
      POSTGRES_DB: leadgen
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

volumes:
  pgdata:
```

**Step 3: Create requirements.txt**

```
# Core
requests>=2.31.0
psycopg2-binary>=2.9.9
python-dotenv>=1.0.0
pyyaml>=6.0.1

# Web scraping
beautifulsoup4>=4.12.0
playwright>=1.40.0

# Google APIs
google-api-python-client>=2.100.0
google-auth-httplib2>=0.1.1
google-auth-oauthlib>=1.1.0
google-generativeai>=0.3.0

# Testing
pytest>=7.4.0
pytest-mock>=3.12.0
responses>=0.24.0
```

**Step 4: Create .env.example**

```
# Database
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_USER=meot
POSTGRES_PASSWORD=meotdev
POSTGRES_DB=leadgen

# Yelp API
YELP_API_KEY=your_yelp_api_key_here

# Google Cloud (OAuth credentials file path)
GOOGLE_CREDENTIALS_PATH=credentials.json
```

**Step 5: Create src/__init__.py and tests/__init__.py**

```python
# Empty init files
```

**Step 6: Start Postgres and verify**

Run: `docker-compose up -d`
Run: `docker-compose ps`
Expected: db service running, port 5432 exposed

**Step 7: Create virtual environment and install deps**

Run: `python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt`
Expected: All packages installed successfully

**Step 8: Install Playwright browsers**

Run: `playwright install chromium`
Expected: Chromium browser downloaded

**Step 9: Commit**

```bash
git add .gitignore docker-compose.yml requirements.txt .env.example src/ tests/
git commit -m "chore: initial project setup with Docker and dependencies"
```

---

## Task 2: Database Layer

**Files:**
- Create: `src/db.py`
- Create: `src/models.py`
- Create: `tests/test_db.py`

**Step 1: Write the failing test for database connection**

```python
# tests/test_db.py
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_db.py -v`
Expected: FAIL with "ModuleNotFoundError: No module named 'src.db'"

**Step 3: Write database connection module**

```python
# src/db.py
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    """Get a connection to the Postgres database."""
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        user=os.getenv("POSTGRES_USER", "meot"),
        password=os.getenv("POSTGRES_PASSWORD", "meotdev"),
        database=os.getenv("POSTGRES_DB", "leadgen"),
    )


def init_db():
    """Initialize database schema."""
    conn = get_connection()
    cursor = conn.cursor()

    # Create businesses table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS businesses (
            id SERIAL PRIMARY KEY,
            yelp_id VARCHAR(255) UNIQUE,
            name VARCHAR(255),
            address VARCHAR(500),
            city VARCHAR(100),
            lat DECIMAL(10, 7),
            lng DECIMAL(10, 7),
            website VARCHAR(500),
            phone VARCHAR(50),
            rating DECIMAL(2, 1),
            review_count INT,
            reviews JSONB,
            photos JSONB,
            categories JSONB,
            sourced_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            -- Scoring
            score INT,
            score_breakdown JSONB,

            -- Contact discovery
            email VARCHAR(255),
            instagram VARCHAR(255),
            facebook VARCHAR(500),
            has_contact_form BOOLEAN,
            contact_method VARCHAR(50),

            -- Pipeline status
            status VARCHAR(50) DEFAULT 'non_lead',
            status_updated_at TIMESTAMP
        )
    """)

    # Create run_logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS run_logs (
            id SERIAL PRIMARY KEY,
            location VARCHAR(255),
            category VARCHAR(100),
            radius VARCHAR(20),
            businesses_found INT,
            ran_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create outreach table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS outreach (
            id SERIAL PRIMARY KEY,
            business_id INT REFERENCES businesses(id),
            channel VARCHAR(50),
            message_content TEXT,
            sent_at TIMESTAMP,
            response VARCHAR(50),
            notes TEXT
        )
    """)

    conn.commit()
    conn.close()
```

**Step 4: Create .env file for local development**

```bash
cp .env.example .env
```

**Step 5: Run test to verify it passes**

Run: `pytest tests/test_db.py -v`
Expected: PASS

**Step 6: Write test for business model operations**

```python
# tests/test_db.py (append to existing)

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
```

**Step 7: Run test to verify it fails**

Run: `pytest tests/test_db.py::test_insert_and_fetch_business -v`
Expected: FAIL with "cannot import name 'insert_business'"

**Step 8: Write models module**

```python
# src/models.py
import json
from src.db import get_connection


def insert_business(data: dict) -> int:
    """Insert a business record. Returns the new ID."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO businesses (
            yelp_id, name, address, city, lat, lng,
            website, phone, rating, review_count,
            reviews, photos, categories
        ) VALUES (
            %(yelp_id)s, %(name)s, %(address)s, %(city)s, %(lat)s, %(lng)s,
            %(website)s, %(phone)s, %(rating)s, %(review_count)s,
            %(reviews)s, %(photos)s, %(categories)s
        )
        ON CONFLICT (yelp_id) DO NOTHING
        RETURNING id
    """, {
        **data,
        "reviews": json.dumps(data.get("reviews", [])),
        "photos": json.dumps(data.get("photos", [])),
        "categories": json.dumps(data.get("categories", [])),
    })

    result = cursor.fetchone()
    conn.commit()
    conn.close()

    return result[0] if result else None


def get_business_by_yelp_id(yelp_id: str) -> dict | None:
    """Fetch a business by Yelp ID."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, yelp_id, name, address, city, lat, lng,
               website, phone, rating, review_count,
               reviews, photos, categories, sourced_at,
               score, score_breakdown, email, instagram, facebook,
               has_contact_form, contact_method, status, status_updated_at
        FROM businesses
        WHERE yelp_id = %s
    """, (yelp_id,))

    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "id": row[0],
        "yelp_id": row[1],
        "name": row[2],
        "address": row[3],
        "city": row[4],
        "lat": float(row[5]) if row[5] else None,
        "lng": float(row[6]) if row[6] else None,
        "website": row[7],
        "phone": row[8],
        "rating": float(row[9]) if row[9] else None,
        "review_count": row[10],
        "reviews": row[11],
        "photos": row[12],
        "categories": row[13],
        "sourced_at": row[14],
        "score": row[15],
        "score_breakdown": row[16],
        "email": row[17],
        "instagram": row[18],
        "facebook": row[19],
        "has_contact_form": row[20],
        "contact_method": row[21],
        "status": row[22],
        "status_updated_at": row[23],
    }


def get_unscored_businesses(limit: int = 100) -> list[dict]:
    """Get businesses that haven't been scored yet."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, yelp_id, name, website, phone, rating, review_count, categories
        FROM businesses
        WHERE score IS NULL
        ORDER BY sourced_at DESC
        LIMIT %s
    """, (limit,))

    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "id": row[0],
            "yelp_id": row[1],
            "name": row[2],
            "website": row[3],
            "phone": row[4],
            "rating": float(row[5]) if row[5] else None,
            "review_count": row[6],
            "categories": row[7],
        }
        for row in rows
    ]


def update_business_score(business_id: int, score: int, breakdown: dict, status: str):
    """Update a business's score and status."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE businesses
        SET score = %s,
            score_breakdown = %s,
            status = %s,
            status_updated_at = CURRENT_TIMESTAMP
        WHERE id = %s
    """, (score, json.dumps(breakdown), status, business_id))

    conn.commit()
    conn.close()


def update_business_contact(business_id: int, email: str = None, instagram: str = None,
                            facebook: str = None, has_contact_form: bool = None,
                            contact_method: str = None):
    """Update a business's contact information."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE businesses
        SET email = COALESCE(%s, email),
            instagram = COALESCE(%s, instagram),
            facebook = COALESCE(%s, facebook),
            has_contact_form = COALESCE(%s, has_contact_form),
            contact_method = COALESCE(%s, contact_method)
        WHERE id = %s
    """, (email, instagram, facebook, has_contact_form, contact_method, business_id))

    conn.commit()
    conn.close()


def get_mqls_for_outreach(limit: int = 20) -> list[dict]:
    """Get MQLs ready for outreach, ordered by score descending."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, yelp_id, name, address, city, website, phone,
               rating, review_count, categories, score, score_breakdown,
               email, instagram, facebook, has_contact_form, contact_method
        FROM businesses
        WHERE status = 'mql'
          AND contact_method IS NOT NULL
          AND contact_method != 'none'
        ORDER BY score DESC
        LIMIT %s
    """, (limit,))

    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "id": row[0],
            "yelp_id": row[1],
            "name": row[2],
            "address": row[3],
            "city": row[4],
            "website": row[5],
            "phone": row[6],
            "rating": float(row[7]) if row[7] else None,
            "review_count": row[8],
            "categories": row[9],
            "score": row[10],
            "score_breakdown": row[11],
            "email": row[12],
            "instagram": row[13],
            "facebook": row[14],
            "has_contact_form": row[15],
            "contact_method": row[16],
        }
        for row in rows
    ]


def log_run(location: str, category: str, radius: str, businesses_found: int) -> int:
    """Log a sourcing run."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO run_logs (location, category, radius, businesses_found)
        VALUES (%s, %s, %s, %s)
        RETURNING id
    """, (location, category, radius, businesses_found))

    result = cursor.fetchone()
    conn.commit()
    conn.close()

    return result[0]


def check_recent_run(location: str, category: str, days: int = 30) -> bool:
    """Check if a run with same location+category happened within N days."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT EXISTS (
            SELECT 1 FROM run_logs
            WHERE location = %s
              AND category = %s
              AND ran_at > CURRENT_TIMESTAMP - INTERVAL '%s days'
        )
    """, (location, category, days))

    result = cursor.fetchone()[0]
    conn.close()

    return result
```

**Step 9: Run all db tests**

Run: `pytest tests/test_db.py -v`
Expected: All PASS

**Step 10: Commit**

```bash
git add src/db.py src/models.py tests/test_db.py
git commit -m "feat: add database layer with connection and models"
```

---

## Task 3: Configuration System

**Files:**
- Create: `src/config.py`
- Create: `config.yaml`
- Create: `tests/test_config.py`

**Step 1: Write failing test for config loading**

```python
# tests/test_config.py
import pytest
from src.config import load_config


def test_load_config_returns_schedule():
    config = load_config()
    assert "schedule" in config
    assert "sourcer" in config["schedule"]
    assert "scorer" in config["schedule"]


def test_load_config_has_locations():
    config = load_config()
    locations = config["schedule"]["sourcer"]["locations"]
    assert len(locations) > 0
    assert "location" in locations[0]
    assert "categories" in locations[0]
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_config.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Create config.yaml**

```yaml
# config.yaml
schedule:
  sourcer:
    time: "06:00"
    locations:
      - location: "Toronto, ON"
        categories: ["beautysalons", "gyms", "spas"]
        radius: "5000"
      - location: "Mississauga, ON"
        categories: ["beautysalons", "restaurants"]
        radius: "5000"
    overlap_days: 30
    max_per_run: 300
  scorer:
    time: "07:00"
    batch_size: 100

scoring:
  thresholds:
    mql_min: 30
    high_priority: 80
  points:
    no_website: 100
    no_https: 15
    not_mobile_friendly: 15
    slow_load: 10
    no_contact_form: 20
    no_email_capture: 20
    outdated_design: 20

services:
  - name: "Landing Page"
    price: 500
    triggers: ["no_website", "outdated_design"]
  - name: "Email Collection"
    price: 500
    triggers: ["no_email_capture"]
  - name: "Contact Form"
    price: 300
    triggers: ["no_contact_form"]
  - name: "Full Redesign"
    price: 1500
    triggers: ["outdated_design", "not_mobile_friendly"]
```

**Step 4: Create config module**

```python
# src/config.py
import os
import yaml

CONFIG_PATH = os.getenv("CONFIG_PATH", "config.yaml")


def load_config() -> dict:
    """Load configuration from YAML file."""
    with open(CONFIG_PATH, "r") as f:
        return yaml.safe_load(f)


def get_scoring_points() -> dict:
    """Get scoring point values."""
    config = load_config()
    return config.get("scoring", {}).get("points", {})


def get_scoring_thresholds() -> dict:
    """Get scoring thresholds."""
    config = load_config()
    return config.get("scoring", {}).get("thresholds", {})


def get_services() -> list[dict]:
    """Get service offerings."""
    config = load_config()
    return config.get("services", [])


def get_sourcer_locations() -> list[dict]:
    """Get configured locations for sourcing."""
    config = load_config()
    return config["schedule"]["sourcer"]["locations"]
```

**Step 5: Run tests**

Run: `pytest tests/test_config.py -v`
Expected: All PASS

**Step 6: Commit**

```bash
git add src/config.py config.yaml tests/test_config.py
git commit -m "feat: add configuration system with YAML config"
```

---

## Task 4: Yelp API Client

**Files:**
- Create: `src/yelp_client.py`
- Create: `tests/test_yelp_client.py`

**Step 1: Write failing test for Yelp search**

```python
# tests/test_yelp_client.py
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_yelp_client.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write Yelp client**

```python
# src/yelp_client.py
import os
import requests
from dotenv import load_dotenv

load_dotenv()

YELP_API_BASE = "https://api.yelp.com/v3"


class YelpClient:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("YELP_API_KEY")
        if not self.api_key:
            raise ValueError("YELP_API_KEY is required")
        self.headers = {"Authorization": f"Bearer {self.api_key}"}

    def search_businesses(
        self,
        location: str,
        category: str,
        radius: int = 5000,
        limit: int = 50,
        offset: int = 0,
    ) -> list[dict]:
        """Search for businesses by location and category."""
        url = f"{YELP_API_BASE}/businesses/search"
        params = {
            "location": location,
            "categories": category,
            "radius": radius,
            "limit": limit,
            "offset": offset,
        }

        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()

        data = response.json()
        return data.get("businesses", [])

    def search_all_businesses(
        self,
        location: str,
        category: str,
        radius: int = 5000,
        max_results: int = 300,
    ) -> list[dict]:
        """Search with pagination, up to max_results."""
        all_businesses = []
        offset = 0
        limit = 50  # Yelp max per request

        while len(all_businesses) < max_results:
            results = self.search_businesses(
                location=location,
                category=category,
                radius=radius,
                limit=limit,
                offset=offset,
            )

            if not results:
                break

            all_businesses.extend(results)
            offset += limit

            # Yelp caps at 1000 results
            if offset >= 1000:
                break

        return all_businesses[:max_results]

    def get_business_details(self, business_id: str) -> dict:
        """Get detailed information for a specific business."""
        url = f"{YELP_API_BASE}/businesses/{business_id}"

        response = requests.get(url, headers=self.headers)
        response.raise_for_status()

        return response.json()

    def get_business_reviews(self, business_id: str, limit: int = 3) -> list[dict]:
        """Get reviews for a business (max 3 on free tier)."""
        url = f"{YELP_API_BASE}/businesses/{business_id}/reviews"
        params = {"limit": limit}

        response = requests.get(url, headers=self.headers, params=params)
        response.raise_for_status()

        data = response.json()
        return data.get("reviews", [])
```

**Step 4: Run tests**

Run: `pytest tests/test_yelp_client.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/yelp_client.py tests/test_yelp_client.py
git commit -m "feat: add Yelp Fusion API client"
```

---

## Task 5: Sourcer Script

**Files:**
- Create: `src/sourcer.py`
- Create: `tests/test_sourcer.py`

**Step 1: Write failing test for sourcer**

```python
# tests/test_sourcer.py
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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_sourcer.py -v`
Expected: FAIL with "cannot import name 'run_sourcer'"

**Step 3: Write sourcer module**

```python
# src/sourcer.py
import argparse
import logging
from src.yelp_client import YelpClient
from src.models import insert_business, get_business_by_yelp_id, log_run, check_recent_run
from src.config import load_config

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def run_sourcer(location: str, category: str, radius: str, max_results: int = 300) -> int:
    """
    Source businesses from Yelp for a given location and category.
    Returns the number of new businesses saved.
    """
    config = load_config()
    overlap_days = config["schedule"]["sourcer"].get("overlap_days", 30)

    # Check for recent run
    if check_recent_run(location, category, overlap_days):
        logger.info(f"Skipping {location}/{category} - searched within {overlap_days} days")
        return 0

    logger.info(f"Starting sourcer for {location}, category: {category}, radius: {radius}m")

    client = YelpClient()

    # Search for businesses
    businesses = client.search_all_businesses(
        location=location,
        category=category,
        radius=int(radius),
        max_results=max_results,
    )

    logger.info(f"Found {len(businesses)} businesses from Yelp search")

    saved_count = 0

    for biz in businesses:
        yelp_id = biz["id"]

        # Skip if already exists
        if get_business_by_yelp_id(yelp_id):
            logger.debug(f"Skipping {yelp_id} - already exists")
            continue

        # Get detailed info
        try:
            details = client.get_business_details(yelp_id)
            reviews = client.get_business_reviews(yelp_id)
        except Exception as e:
            logger.warning(f"Failed to get details for {yelp_id}: {e}")
            continue

        # Extract website from Yelp page (Yelp doesn't always include it)
        # The website field is not in standard API response, we'll check during scoring
        website = details.get("website") or details.get("url", "")

        # Prepare data
        business_data = {
            "yelp_id": yelp_id,
            "name": details.get("name"),
            "address": details.get("location", {}).get("address1", ""),
            "city": details.get("location", {}).get("city", ""),
            "lat": details.get("coordinates", {}).get("latitude"),
            "lng": details.get("coordinates", {}).get("longitude"),
            "website": website if not website.startswith("https://www.yelp.com") else None,
            "phone": details.get("phone"),
            "rating": details.get("rating"),
            "review_count": details.get("review_count"),
            "reviews": reviews,
            "photos": details.get("photos", []),
            "categories": details.get("categories", []),
        }

        result = insert_business(business_data)
        if result:
            saved_count += 1
            logger.debug(f"Saved business: {business_data['name']}")

    # Log the run
    log_run(location, category, radius, saved_count)

    logger.info(f"Sourcer complete. Saved {saved_count} new businesses.")
    return saved_count


def main():
    parser = argparse.ArgumentParser(description="Source businesses from Yelp")
    parser.add_argument("--location", required=True, help="Location to search (e.g., 'Toronto, ON')")
    parser.add_argument("--category", required=True, help="Business category (e.g., 'beautysalons')")
    parser.add_argument("--radius", default="5000", help="Search radius in meters (default: 5000)")
    parser.add_argument("--max", type=int, default=300, help="Max businesses to fetch (default: 300)")

    args = parser.parse_args()

    from src.db import init_db
    init_db()

    run_sourcer(args.location, args.category, args.radius, args.max)


if __name__ == "__main__":
    main()
```

**Step 4: Run tests**

Run: `pytest tests/test_sourcer.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/sourcer.py tests/test_sourcer.py
git commit -m "feat: add sourcer script for Yelp business collection"
```

---

## Task 6: Website Analyzer (Automated Checks)

**Files:**
- Create: `src/analyzer.py`
- Create: `tests/test_analyzer.py`

**Step 1: Write failing tests for automated website checks**

```python
# tests/test_analyzer.py
import pytest
import responses
from src.analyzer import (
    check_https,
    check_mobile_friendly,
    check_load_time,
    check_contact_form,
    check_email_capture,
    analyze_website,
)


def test_check_https_returns_true_for_https():
    assert check_https("https://example.com") is True


def test_check_https_returns_false_for_http():
    assert check_https("http://example.com") is False


@responses.activate
def test_check_contact_form_finds_form():
    responses.add(
        responses.GET,
        "https://example.com",
        body="""
        <html>
        <body>
            <form action="/contact" method="post">
                <input type="text" name="name">
                <input type="email" name="email">
                <textarea name="message"></textarea>
                <button type="submit">Send</button>
            </form>
        </body>
        </html>
        """,
        status=200,
    )

    assert check_contact_form("https://example.com") is True


@responses.activate
def test_check_contact_form_returns_false_when_no_form():
    responses.add(
        responses.GET,
        "https://example.com",
        body="<html><body><p>Hello world</p></body></html>",
        status=200,
    )

    assert check_contact_form("https://example.com") is False


@responses.activate
def test_analyze_website_returns_score_breakdown():
    responses.add(
        responses.GET,
        "http://example.com",
        body="<html><head></head><body><p>No forms here</p></body></html>",
        status=200,
    )

    result = analyze_website("http://example.com")

    assert "score" in result
    assert "breakdown" in result
    assert result["breakdown"]["no_https"] is True  # HTTP site
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_analyzer.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write analyzer module**

```python
# src/analyzer.py
import time
import re
import requests
from bs4 import BeautifulSoup
from src.config import get_scoring_points

# Timeout for requests
REQUEST_TIMEOUT = 10


def check_https(url: str) -> bool:
    """Check if URL uses HTTPS."""
    return url.lower().startswith("https://")


def fetch_page(url: str) -> tuple[str | None, float]:
    """Fetch a page and return (html, load_time_seconds)."""
    try:
        start = time.time()
        response = requests.get(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)
        load_time = time.time() - start

        if response.status_code == 200:
            return response.text, load_time
        return None, load_time
    except Exception:
        return None, 0


def check_mobile_friendly(html: str) -> bool:
    """Check if page has viewport meta tag (basic mobile check)."""
    if not html:
        return False

    soup = BeautifulSoup(html, "html.parser")
    viewport = soup.find("meta", attrs={"name": "viewport"})
    return viewport is not None


def check_load_time(load_time: float, threshold: float = 3.0) -> bool:
    """Check if load time is acceptable (under threshold)."""
    return load_time <= threshold


def check_contact_form(url: str, html: str = None) -> bool:
    """Check if page has a contact form."""
    if html is None:
        html, _ = fetch_page(url)

    if not html:
        return False

    soup = BeautifulSoup(html, "html.parser")

    # Look for forms with contact-related inputs
    forms = soup.find_all("form")
    for form in forms:
        inputs = form.find_all(["input", "textarea"])
        input_names = [inp.get("name", "").lower() for inp in inputs]
        input_types = [inp.get("type", "").lower() for inp in inputs]

        # Check for email input or message/contact fields
        has_email = "email" in input_types or any("email" in n for n in input_names)
        has_message = any(
            keyword in " ".join(input_names)
            for keyword in ["message", "comment", "inquiry", "question"]
        )

        if has_email or has_message:
            return True

    return False


def check_email_capture(html: str) -> bool:
    """Check if page has email capture (newsletter signup, etc.)."""
    if not html:
        return False

    soup = BeautifulSoup(html, "html.parser")

    # Look for email inputs outside contact forms
    email_inputs = soup.find_all("input", attrs={"type": "email"})
    if email_inputs:
        return True

    # Look for newsletter-related text
    newsletter_keywords = ["newsletter", "subscribe", "signup", "sign up", "mailing list"]
    text = soup.get_text().lower()

    return any(keyword in text for keyword in newsletter_keywords)


def extract_social_links(html: str) -> dict:
    """Extract social media links from page."""
    result = {"instagram": None, "facebook": None}

    if not html:
        return result

    soup = BeautifulSoup(html, "html.parser")
    links = soup.find_all("a", href=True)

    for link in links:
        href = link["href"].lower()

        if "instagram.com" in href:
            # Extract handle from URL
            match = re.search(r"instagram\.com/([^/?]+)", href)
            if match:
                result["instagram"] = match.group(1)

        if "facebook.com" in href:
            result["facebook"] = href

    return result


def analyze_website(url: str) -> dict:
    """
    Perform automated analysis of a website.
    Returns score and breakdown of issues found.
    """
    points = get_scoring_points()
    breakdown = {
        "no_https": False,
        "not_mobile_friendly": False,
        "slow_load": False,
        "no_contact_form": False,
        "no_email_capture": False,
    }
    score = 0

    # Normalize URL
    if not url.startswith(("http://", "https://")):
        url = "http://" + url

    # Check HTTPS
    if not check_https(url):
        breakdown["no_https"] = True
        score += points.get("no_https", 15)

    # Fetch page
    html, load_time = fetch_page(url)

    if html:
        # Mobile friendly
        if not check_mobile_friendly(html):
            breakdown["not_mobile_friendly"] = True
            score += points.get("not_mobile_friendly", 15)

        # Load time
        if not check_load_time(load_time):
            breakdown["slow_load"] = True
            score += points.get("slow_load", 10)

        # Contact form
        if not check_contact_form(url, html):
            breakdown["no_contact_form"] = True
            score += points.get("no_contact_form", 20)

        # Email capture
        if not check_email_capture(html):
            breakdown["no_email_capture"] = True
            score += points.get("no_email_capture", 20)

        # Extract social links for contact discovery
        social = extract_social_links(html)
        breakdown["instagram"] = social["instagram"]
        breakdown["facebook"] = social["facebook"]
    else:
        # Site unreachable - might be down or blocking
        breakdown["unreachable"] = True
        score += 30  # Unreachable sites are problematic

    return {
        "score": score,
        "breakdown": breakdown,
        "load_time": load_time,
    }
```

**Step 4: Run tests**

Run: `pytest tests/test_analyzer.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/analyzer.py tests/test_analyzer.py
git commit -m "feat: add website analyzer for automated scoring checks"
```

---

## Task 7: Gemini Vision Integration

**Files:**
- Create: `src/gemini_client.py`
- Create: `tests/test_gemini_client.py`

**Step 1: Write failing test for Gemini design analysis**

```python
# tests/test_gemini_client.py
import pytest
from unittest.mock import Mock, patch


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
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_gemini_client.py -v`
Expected: FAIL with "ModuleNotFoundError"

**Step 3: Write Gemini client**

```python
# src/gemini_client.py
import os
import re
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

DESIGN_ANALYSIS_PROMPT = """
Analyze this website screenshot and rate its design quality.

Rate the design from 1-10 where:
- 1-3: Very outdated, looks like it's from 2000s
- 4-5: Dated, needs modernization
- 6-7: Acceptable but could be improved
- 8-10: Modern, professional design

List specific issues you notice:
- Layout problems
- Typography issues
- Color scheme problems
- Image quality issues
- Mobile responsiveness concerns

Be critical - we're looking for sites that need professional help.

Format your response as:
Rating: X/10
Issues: [comma-separated list of issues]
"""


def configure_gemini(api_key: str = None):
    """Configure Gemini API."""
    key = api_key or GEMINI_API_KEY
    if not key:
        raise ValueError("GEMINI_API_KEY is required")
    genai.configure(api_key=key)


def analyze_design(screenshot_bytes: bytes) -> dict:
    """
    Analyze a website screenshot using Gemini Vision.
    Returns rating, issues list, and whether design is considered outdated.
    """
    configure_gemini()

    model = genai.GenerativeModel("gemini-1.5-flash")

    response = model.generate_content([
        DESIGN_ANALYSIS_PROMPT,
        {"mime_type": "image/png", "data": screenshot_bytes}
    ])

    text = response.text

    # Parse rating
    rating_match = re.search(r"Rating:\s*(\d+)/10", text)
    rating = int(rating_match.group(1)) if rating_match else 5

    # Parse issues
    issues_match = re.search(r"Issues:\s*(.+)", text, re.IGNORECASE)
    issues = []
    if issues_match:
        issues = [i.strip() for i in issues_match.group(1).split(",")]

    return {
        "rating": rating,
        "issues": issues,
        "is_outdated": rating <= 5,
        "raw_response": text,
    }
```

**Step 4: Run tests**

Run: `pytest tests/test_gemini_client.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/gemini_client.py tests/test_gemini_client.py
git commit -m "feat: add Gemini Vision client for design analysis"
```

---

## Task 8: Screenshot Capture

**Files:**
- Create: `src/screenshot.py`
- Create: `tests/test_screenshot.py`

**Step 1: Write failing test**

```python
# tests/test_screenshot.py
import pytest
from src.screenshot import capture_screenshot


@pytest.mark.skip(reason="Requires Playwright and real browser - run manually")
def test_capture_screenshot_returns_bytes():
    screenshot = capture_screenshot("https://example.com")
    assert screenshot is not None
    assert isinstance(screenshot, bytes)
    assert len(screenshot) > 0
```

**Step 2: Write screenshot module**

```python
# src/screenshot.py
import logging
from playwright.sync_api import sync_playwright

logger = logging.getLogger(__name__)


def capture_screenshot(url: str, width: int = 1280, height: int = 800) -> bytes | None:
    """
    Capture a screenshot of a webpage using Playwright.
    Returns PNG bytes or None if capture fails.
    """
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": width, "height": height})

            # Navigate with timeout
            page.goto(url, timeout=15000, wait_until="networkidle")

            # Wait a bit for any animations
            page.wait_for_timeout(1000)

            # Capture screenshot
            screenshot = page.screenshot(full_page=False)

            browser.close()
            return screenshot
    except Exception as e:
        logger.warning(f"Screenshot capture failed for {url}: {e}")
        return None
```

**Step 3: Commit**

```bash
git add src/screenshot.py tests/test_screenshot.py
git commit -m "feat: add screenshot capture using Playwright"
```

---

## Task 9: Scorer Script

**Files:**
- Create: `src/scorer.py`
- Create: `tests/test_scorer.py`

**Step 1: Write failing test**

```python
# tests/test_scorer.py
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
    result = score_business({"id": 1, "website": None, "name": "Test"})
    assert result["score"] == 100
    assert result["breakdown"]["no_website"] is True


@patch("src.scorer.analyze_website")
def test_score_business_with_website_uses_analyzer(mock_analyze):
    mock_analyze.return_value = {
        "score": 35,
        "breakdown": {"no_https": True, "no_contact_form": True},
    }

    result = score_business({"id": 1, "website": "http://example.com", "name": "Test"})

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
    }

    run_scorer()

    biz = get_business_by_yelp_id("test-scorer-1")
    assert biz["score"] == 100
    assert biz["status"] == "mql"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_scorer.py -v`
Expected: FAIL with "cannot import name 'score_business'"

**Step 3: Write scorer module**

```python
# src/scorer.py
import argparse
import logging
from src.models import get_unscored_businesses, update_business_score, update_business_contact
from src.analyzer import analyze_website, extract_social_links, fetch_page
from src.gemini_client import analyze_design
from src.screenshot import capture_screenshot
from src.config import get_scoring_points, get_scoring_thresholds

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def score_business(business: dict, use_gemini: bool = True) -> dict:
    """
    Score a single business based on website analysis.
    Returns score, breakdown, and recommended status.
    """
    points = get_scoring_points()
    thresholds = get_scoring_thresholds()

    website = business.get("website")
    breakdown = {}
    score = 0
    contact_info = {}

    # No website = highest score (they need our help most)
    if not website:
        score = points.get("no_website", 100)
        breakdown["no_website"] = True
        status = "mql"  # Automatic MQL

        return {
            "score": score,
            "breakdown": breakdown,
            "status": status,
            "contact_info": contact_info,
        }

    # Has website - analyze it
    analysis = analyze_website(website)
    score = analysis["score"]
    breakdown = analysis["breakdown"]

    # Extract contact info from breakdown
    if breakdown.get("instagram"):
        contact_info["instagram"] = breakdown.pop("instagram")
    if breakdown.get("facebook"):
        contact_info["facebook"] = breakdown.pop("facebook")

    # Gemini design analysis (optional, for sites with websites)
    if use_gemini and score < 60:  # Only analyze if not already high score
        try:
            screenshot = capture_screenshot(website)
            if screenshot:
                design_result = analyze_design(screenshot)
                if design_result["is_outdated"]:
                    breakdown["outdated_design"] = True
                    breakdown["design_issues"] = design_result["issues"]
                    score += points.get("outdated_design", 20)
        except Exception as e:
            logger.warning(f"Gemini analysis failed for {website}: {e}")

    # Determine status
    if score >= thresholds.get("mql_min", 30):
        status = "mql"
    else:
        status = "non_lead"  # Not worth pursuing

    return {
        "score": score,
        "breakdown": breakdown,
        "status": status,
        "contact_info": contact_info,
    }


def discover_contact_method(business: dict, contact_info: dict) -> str:
    """Determine the best contact method for a business."""
    # Priority: email > instagram > facebook > contact_form > phone > none

    if contact_info.get("email"):
        return "email"
    if contact_info.get("instagram"):
        return "instagram"
    if contact_info.get("facebook"):
        return "facebook"
    if business.get("has_contact_form"):
        return "contact_form"
    if business.get("phone"):
        return "phone"
    return "none"


def run_scorer(batch_size: int = 100, use_gemini: bool = True):
    """Score all unscored businesses."""
    businesses = get_unscored_businesses(limit=batch_size)

    logger.info(f"Scoring {len(businesses)} businesses")

    for biz in businesses:
        logger.debug(f"Scoring: {biz['name']}")

        try:
            result = score_business(biz, use_gemini=use_gemini)

            # Update score
            update_business_score(
                business_id=biz["id"],
                score=result["score"],
                breakdown=result["breakdown"],
                status=result["status"],
            )

            # Update contact info if found
            contact_info = result.get("contact_info", {})
            if contact_info:
                contact_method = discover_contact_method(biz, contact_info)
                update_business_contact(
                    business_id=biz["id"],
                    email=contact_info.get("email"),
                    instagram=contact_info.get("instagram"),
                    facebook=contact_info.get("facebook"),
                    contact_method=contact_method,
                )

            logger.info(f"Scored {biz['name']}: {result['score']} -> {result['status']}")

        except Exception as e:
            logger.error(f"Failed to score {biz['name']}: {e}")

    logger.info("Scoring complete")


def main():
    parser = argparse.ArgumentParser(description="Score businesses based on website analysis")
    parser.add_argument("--batch", type=int, default=100, help="Batch size (default: 100)")
    parser.add_argument("--no-gemini", action="store_true", help="Skip Gemini design analysis")

    args = parser.parse_args()

    from src.db import init_db
    init_db()

    run_scorer(batch_size=args.batch, use_gemini=not args.no_gemini)


if __name__ == "__main__":
    main()
```

**Step 4: Run tests**

Run: `pytest tests/test_scorer.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add src/scorer.py tests/test_scorer.py
git commit -m "feat: add scorer script with website analysis and Gemini integration"
```

---

## Task 10: Google Auth Setup

**Files:**
- Create: `src/google_auth.py`
- Create: `tests/test_google_auth.py`

**Step 1: Write failing test**

```python
# tests/test_google_auth.py
import pytest
from unittest.mock import patch, Mock


@patch("src.google_auth.InstalledAppFlow")
@patch("src.google_auth.os.path.exists")
def test_get_credentials_creates_flow_if_no_token(mock_exists, mock_flow):
    mock_exists.return_value = False
    mock_creds = Mock()
    mock_flow.from_client_secrets_file.return_value.run_local_server.return_value = mock_creds

    from src.google_auth import get_credentials

    creds = get_credentials()

    assert creds == mock_creds
```

**Step 2: Write Google auth module**

```python
# src/google_auth.py
import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# Scopes for Gmail and Sheets
SCOPES = [
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/spreadsheets",
]

TOKEN_PATH = os.getenv("GOOGLE_TOKEN_PATH", "token.json")
CREDENTIALS_PATH = os.getenv("GOOGLE_CREDENTIALS_PATH", "credentials.json")


def get_credentials() -> Credentials:
    """Get or refresh Google OAuth credentials."""
    creds = None

    # Load existing token
    if os.path.exists(TOKEN_PATH):
        creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

    # Refresh or create new credentials
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(CREDENTIALS_PATH):
                raise FileNotFoundError(
                    f"Google credentials file not found at {CREDENTIALS_PATH}. "
                    "Download it from Google Cloud Console."
                )
            flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
            creds = flow.run_local_server(port=0)

        # Save token for next time
        with open(TOKEN_PATH, "w") as token:
            token.write(creds.to_json())

    return creds
```

**Step 3: Run tests**

Run: `pytest tests/test_google_auth.py -v`
Expected: All PASS

**Step 4: Commit**

```bash
git add src/google_auth.py tests/test_google_auth.py
git commit -m "feat: add Google OAuth authentication helper"
```

---

## Task 11: Gmail Draft Creator

**Files:**
- Create: `src/gmail_client.py`
- Create: `tests/test_gmail_client.py`

**Step 1: Write failing test**

```python
# tests/test_gmail_client.py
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
```

**Step 2: Write Gmail client**

```python
# src/gmail_client.py
import base64
from email.mime.text import MIMEText
from googleapiclient.discovery import build
from src.google_auth import get_credentials


class GmailClient:
    def __init__(self):
        creds = get_credentials()
        self.service = build("gmail", "v1", credentials=creds)

    def create_draft(self, to: str, subject: str, body: str) -> str:
        """
        Create an email draft.
        Returns the draft ID.
        """
        message = MIMEText(body)
        message["to"] = to
        message["subject"] = subject

        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()

        draft = self.service.users().drafts().create(
            userId="me",
            body={"message": {"raw": raw}}
        ).execute()

        return draft["id"]

    def list_drafts(self, max_results: int = 10) -> list[dict]:
        """List existing drafts."""
        results = self.service.users().drafts().list(
            userId="me",
            maxResults=max_results
        ).execute()

        return results.get("drafts", [])
```

**Step 3: Run tests**

Run: `pytest tests/test_gmail_client.py -v`
Expected: All PASS

**Step 4: Commit**

```bash
git add src/gmail_client.py tests/test_gmail_client.py
git commit -m "feat: add Gmail client for creating email drafts"
```

---

## Task 12: Google Sheets Client

**Files:**
- Create: `src/sheets_client.py`
- Create: `tests/test_sheets_client.py`

**Step 1: Write failing test**

```python
# tests/test_sheets_client.py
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
```

**Step 2: Write Sheets client**

```python
# src/sheets_client.py
import os
from googleapiclient.discovery import build
from src.google_auth import get_credentials

SPREADSHEET_ID = os.getenv("GOOGLE_SHEET_ID")


class SheetsClient:
    def __init__(self, spreadsheet_id: str = None):
        self.spreadsheet_id = spreadsheet_id or SPREADSHEET_ID
        if not self.spreadsheet_id:
            raise ValueError("GOOGLE_SHEET_ID is required")

        creds = get_credentials()
        self.service = build("sheets", "v4", credentials=creds)

    def append_row(self, values: list, sheet_name: str = "Leads"):
        """Append a row to the sheet."""
        range_name = f"{sheet_name}!A:Z"

        self.service.spreadsheets().values().append(
            spreadsheetId=self.spreadsheet_id,
            range=range_name,
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": [values]}
        ).execute()

    def update_row(self, row_number: int, values: list, sheet_name: str = "Leads"):
        """Update a specific row."""
        range_name = f"{sheet_name}!A{row_number}:Z{row_number}"

        self.service.spreadsheets().values().update(
            spreadsheetId=self.spreadsheet_id,
            range=range_name,
            valueInputOption="USER_ENTERED",
            body={"values": [values]}
        ).execute()

    def get_all_rows(self, sheet_name: str = "Leads") -> list[list]:
        """Get all rows from sheet."""
        range_name = f"{sheet_name}!A:Z"

        result = self.service.spreadsheets().values().get(
            spreadsheetId=self.spreadsheet_id,
            range=range_name
        ).execute()

        return result.get("values", [])

    def find_row_by_yelp_id(self, yelp_id: str, sheet_name: str = "Leads") -> int | None:
        """Find row number by Yelp ID (assumes Yelp ID is in column B)."""
        rows = self.get_all_rows(sheet_name)

        for i, row in enumerate(rows):
            if len(row) > 1 and row[1] == yelp_id:
                return i + 1  # 1-indexed

        return None

    def setup_headers(self, sheet_name: str = "Leads"):
        """Set up header row if sheet is empty."""
        rows = self.get_all_rows(sheet_name)

        if not rows:
            headers = [
                "Name", "Yelp ID", "Website", "Score", "Status",
                "Contact Method", "Email", "Instagram", "Facebook",
                "Services Recommended", "Email Sent Date", "Response", "Notes"
            ]
            self.append_row(headers, sheet_name)
```

**Step 3: Run tests**

Run: `pytest tests/test_sheets_client.py -v`
Expected: All PASS

**Step 4: Commit**

```bash
git add src/sheets_client.py tests/test_sheets_client.py
git commit -m "feat: add Google Sheets client for lead tracking"
```

---

## Task 13: Email Template Generator

**Files:**
- Create: `src/email_generator.py`
- Create: `tests/test_email_generator.py`

**Step 1: Write failing test**

```python
# tests/test_email_generator.py
import pytest
from src.email_generator import generate_email


def test_generate_email_includes_business_name():
    business = {
        "name": "Test Salon",
        "score_breakdown": {"no_website": True},
        "categories": [{"title": "Beauty Salons"}],
    }

    result = generate_email(business)

    assert "Test Salon" in result["subject"]
    assert "Test Salon" in result["body"]


def test_generate_email_recommends_services_based_on_issues():
    business = {
        "name": "Test Salon",
        "score_breakdown": {"no_contact_form": True, "no_email_capture": True},
        "categories": [{"title": "Beauty Salons"}],
    }

    result = generate_email(business)

    assert "Contact Form" in result["body"] or "Email Collection" in result["body"]
```

**Step 2: Write email generator**

```python
# src/email_generator.py
from src.config import get_services

EMAIL_TEMPLATE = """Hi {business_name} team,

I came across your business and noticed {main_issue}. I specialize in helping {category} businesses improve their online presence.

Based on what I saw, here's what I can offer:

{services_list}

I'd love to chat about how these could help bring in more customers. Would you have 15 minutes this week for a quick call?

Best,
[Your Name]
MEOT Labs
"""


def get_main_issue_text(breakdown: dict) -> str:
    """Convert score breakdown to human-readable issue."""
    if breakdown.get("no_website"):
        return "you don't have a website yet"

    issues = []
    if breakdown.get("no_https"):
        issues.append("your site isn't secure (no HTTPS)")
    if breakdown.get("not_mobile_friendly"):
        issues.append("your site could use mobile optimization")
    if breakdown.get("no_contact_form"):
        issues.append("there's no easy way for customers to reach you online")
    if breakdown.get("no_email_capture"):
        issues.append("you might be missing out on building an email list")
    if breakdown.get("outdated_design"):
        issues.append("your website design could use a refresh")

    if not issues:
        return "some opportunities to improve your online presence"

    return issues[0]  # Lead with the most impactful issue


def get_recommended_services(breakdown: dict) -> list[dict]:
    """Get services to recommend based on issues found."""
    services = get_services()
    recommended = []

    for service in services:
        triggers = service.get("triggers", [])
        for trigger in triggers:
            if breakdown.get(trigger):
                recommended.append(service)
                break  # Only add once per service

    return recommended


def format_services_list(services: list[dict]) -> str:
    """Format services as a bulleted list."""
    lines = []
    for svc in services:
        lines.append(f"- {svc['name']}: ${svc['price']}")

    return "\n".join(lines) if lines else "- Custom solution based on your needs"


def generate_email(business: dict, use_gemini: bool = False) -> dict:
    """
    Generate a personalized email for a business.
    Returns dict with 'subject' and 'body'.
    """
    name = business.get("name", "there")
    breakdown = business.get("score_breakdown", {})
    categories = business.get("categories", [])

    category = categories[0].get("title", "local") if categories else "local"
    main_issue = get_main_issue_text(breakdown)
    services = get_recommended_services(breakdown)
    services_list = format_services_list(services)

    body = EMAIL_TEMPLATE.format(
        business_name=name,
        main_issue=main_issue,
        category=category.lower(),
        services_list=services_list,
    )

    subject = f"Quick question about {name}'s online presence"

    return {
        "subject": subject,
        "body": body,
    }
```

**Step 3: Run tests**

Run: `pytest tests/test_email_generator.py -v`
Expected: All PASS

**Step 4: Commit**

```bash
git add src/email_generator.py tests/test_email_generator.py
git commit -m "feat: add email template generator with service recommendations"
```

---

## Task 14: Converter Script

**Files:**
- Create: `src/converter.py`
- Create: `tests/test_converter.py`

**Step 1: Write failing test**

```python
# tests/test_converter.py
import pytest
from unittest.mock import patch, Mock
from src.converter import run_converter


@patch("src.converter.SheetsClient")
@patch("src.converter.GmailClient")
@patch("src.converter.get_mqls_for_outreach")
def test_run_converter_creates_drafts_and_syncs_sheet(
    mock_get_mqls, mock_gmail, mock_sheets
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

    run_converter(limit=10)

    # Verify draft was created
    mock_gmail_instance.create_draft.assert_called_once()

    # Verify sheet was updated
    mock_sheets_instance.append_row.assert_called()
```

**Step 2: Write converter module**

```python
# src/converter.py
import argparse
import logging
from src.models import get_mqls_for_outreach, update_business_score
from src.gmail_client import GmailClient
from src.sheets_client import SheetsClient
from src.email_generator import generate_email, get_recommended_services

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def run_converter(limit: int = 20):
    """
    Process MQLs: create email drafts and sync to Google Sheets.
    """
    mqls = get_mqls_for_outreach(limit=limit)

    if not mqls:
        logger.info("No MQLs ready for outreach")
        return

    logger.info(f"Processing {len(mqls)} MQLs")

    gmail = GmailClient()
    sheets = SheetsClient()

    # Ensure headers exist
    sheets.setup_headers()

    for mql in mqls:
        logger.info(f"Processing: {mql['name']}")

        try:
            # Generate email if contact method is email
            if mql["contact_method"] == "email" and mql.get("email"):
                email = generate_email(mql)
                draft_id = gmail.create_draft(
                    to=mql["email"],
                    subject=email["subject"],
                    body=email["body"],
                )
                logger.info(f"Created draft {draft_id} for {mql['name']}")

            # Get recommended services for sheet
            services = get_recommended_services(mql.get("score_breakdown", {}))
            services_str = ", ".join(s["name"] for s in services)

            # Sync to sheet
            row = [
                mql["name"],
                mql["yelp_id"],
                mql.get("website", ""),
                mql["score"],
                "sql",  # Marking as SQL since we're preparing outreach
                mql["contact_method"],
                mql.get("email", ""),
                mql.get("instagram", ""),
                mql.get("facebook", ""),
                services_str,
                "",  # Email sent date - user fills in
                "",  # Response - user fills in
                "",  # Notes - user fills in
            ]

            # Check if already in sheet
            existing_row = sheets.find_row_by_yelp_id(mql["yelp_id"])
            if existing_row:
                sheets.update_row(existing_row, row)
            else:
                sheets.append_row(row)

            # Update status to SQL
            update_business_score(
                business_id=mql["id"],
                score=mql["score"],
                breakdown=mql.get("score_breakdown", {}),
                status="sql",
            )

        except Exception as e:
            logger.error(f"Failed to process {mql['name']}: {e}")

    logger.info("Converter complete")


def main():
    parser = argparse.ArgumentParser(description="Convert MQLs to outreach")
    parser.add_argument("--limit", type=int, default=20, help="Max leads to process (default: 20)")

    args = parser.parse_args()

    from src.db import init_db
    init_db()

    run_converter(limit=args.limit)


if __name__ == "__main__":
    main()
```

**Step 3: Run tests**

Run: `pytest tests/test_converter.py -v`
Expected: All PASS

**Step 4: Commit**

```bash
git add src/converter.py tests/test_converter.py
git commit -m "feat: add converter script for outreach and sheet sync"
```

---

## Task 15: Docker Scheduler

**Files:**
- Modify: `docker-compose.yml`
- Create: `scheduler/Dockerfile`
- Create: `scheduler/crontab`
- Create: `scheduler/entrypoint.sh`

**Step 1: Create scheduler Dockerfile**

```dockerfile
# scheduler/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install cron
RUN apt-get update && apt-get install -y cron && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright
RUN pip install playwright && playwright install chromium && playwright install-deps

# Copy app code
COPY src/ ./src/
COPY config.yaml .

# Copy crontab
COPY scheduler/crontab /etc/cron.d/leadgen-cron
RUN chmod 0644 /etc/cron.d/leadgen-cron
RUN crontab /etc/cron.d/leadgen-cron

# Copy entrypoint
COPY scheduler/entrypoint.sh .
RUN chmod +x entrypoint.sh

CMD ["./entrypoint.sh"]
```

**Step 2: Create crontab file**

```cron
# scheduler/crontab
# Run sourcer at 6:00 AM daily
0 6 * * * cd /app && python -m src.sourcer --location "Toronto, ON" --category beautysalons >> /var/log/cron.log 2>&1

# Run scorer at 7:00 AM daily
0 7 * * * cd /app && python -m src.scorer >> /var/log/cron.log 2>&1

# Empty line required
```

**Step 3: Create entrypoint script**

```bash
#!/bin/bash
# scheduler/entrypoint.sh

# Export environment variables for cron
printenv | grep -v "no_proxy" >> /etc/environment

# Start cron in foreground
cron -f
```

**Step 4: Update docker-compose.yml**

```yaml
version: '3.8'

services:
  db:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: meot
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-meotdev}
      POSTGRES_DB: leadgen
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

  scheduler:
    build:
      context: .
      dockerfile: scheduler/Dockerfile
    depends_on:
      - db
    environment:
      POSTGRES_HOST: db
      POSTGRES_PORT: 5432
      POSTGRES_USER: meot
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-meotdev}
      POSTGRES_DB: leadgen
      YELP_API_KEY: ${YELP_API_KEY}
      GEMINI_API_KEY: ${GEMINI_API_KEY}
    volumes:
      - ./logs:/var/log

volumes:
  pgdata:
```

**Step 5: Create logs directory**

Run: `mkdir -p logs scheduler`

**Step 6: Commit**

```bash
git add docker-compose.yml scheduler/
git commit -m "feat: add Docker scheduler for automated sourcing and scoring"
```

---

## Task 16: Integration Test & Documentation

**Files:**
- Create: `tests/test_integration.py`
- Update: `README.md` (create if not exists)

**Step 1: Write integration test**

```python
# tests/test_integration.py
import pytest
from unittest.mock import patch, Mock
from src.db import init_db, get_connection
from src.models import insert_business, get_business_by_yelp_id
from src.sourcer import run_sourcer
from src.scorer import run_scorer


@pytest.fixture(autouse=True)
def setup_db():
    init_db()
    yield
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM businesses WHERE yelp_id LIKE 'integration-test-%'")
    cursor.execute("DELETE FROM run_logs WHERE location = 'Integration Test'")
    conn.commit()
    conn.close()


@patch("src.scorer.capture_screenshot")
@patch("src.scorer.analyze_design")
def test_full_pipeline_without_website(mock_design, mock_screenshot):
    """Test: business with no website should become MQL with score 100."""

    # Insert business directly (simulating sourcer output)
    insert_business({
        "yelp_id": "integration-test-no-website",
        "name": "No Website Salon",
        "address": "123 Test St",
        "city": "Toronto",
        "lat": 43.65,
        "lng": -79.38,
        "website": None,  # No website
        "phone": "+14165551234",
        "rating": 4.5,
        "review_count": 30,
        "reviews": [],
        "photos": [],
        "categories": [{"alias": "beautysalons", "title": "Beauty Salons"}],
    })

    # Run scorer
    run_scorer(batch_size=10, use_gemini=False)

    # Verify result
    biz = get_business_by_yelp_id("integration-test-no-website")
    assert biz["score"] == 100
    assert biz["status"] == "mql"
    assert biz["score_breakdown"]["no_website"] is True
```

**Step 2: Create README**

```markdown
# MEOT Lead Generation System

Automated lead generation for MEOT Labs software agency.

## Quick Start

1. **Set up environment:**
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

2. **Start Postgres:**
   ```bash
   docker-compose up -d db
   ```

3. **Install dependencies:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   playwright install chromium
   ```

4. **Initialize database:**
   ```bash
   python -c "from src.db import init_db; init_db()"
   ```

5. **Run manually:**
   ```bash
   # Source businesses
   python -m src.sourcer --location "Toronto, ON" --category beautysalons

   # Score businesses
   python -m src.scorer

   # Generate outreach (requires Google OAuth setup)
   python -m src.converter --limit 20
   ```

## Google OAuth Setup

1. Create a project in Google Cloud Console
2. Enable Gmail API and Sheets API
3. Create OAuth credentials (Desktop app)
4. Download `credentials.json` to project root
5. Run converter once to complete OAuth flow

## Scheduled Runs

Start the full stack with scheduler:
```bash
docker-compose up -d
```

- Sourcer runs daily at 6:00 AM
- Scorer runs daily at 7:00 AM
- Converter runs manually when you're ready to do outreach

## Configuration

Edit `config.yaml` to customize:
- Target locations and categories
- Scoring thresholds and point values
- Service offerings and prices
```

**Step 3: Run integration test**

Run: `pytest tests/test_integration.py -v`
Expected: All PASS

**Step 4: Commit**

```bash
git add tests/test_integration.py README.md
git commit -m "docs: add README and integration tests"
```

---

## Summary

**Total Tasks:** 16

**What was built:**
1. Project setup with Docker Postgres
2. Database layer with models
3. Configuration system
4. Yelp API client
5. Sourcer script
6. Website analyzer (automated checks)
7. Gemini Vision integration
8. Screenshot capture
9. Scorer script
10. Google OAuth setup
11. Gmail draft creator
12. Google Sheets client
13. Email template generator
14. Converter script
15. Docker scheduler
16. Integration tests and documentation

**To run the system:**
```bash
# One-time setup
docker-compose up -d db
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium

# Manual run
python -m src.sourcer --location "Toronto, ON" --category beautysalons
python -m src.scorer
python -m src.converter --limit 20

# Or start scheduled runs
docker-compose up -d
```

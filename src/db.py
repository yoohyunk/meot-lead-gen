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

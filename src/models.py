from __future__ import annotations

import json
from typing import Optional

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

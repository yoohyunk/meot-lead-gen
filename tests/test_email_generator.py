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

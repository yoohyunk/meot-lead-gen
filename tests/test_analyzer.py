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

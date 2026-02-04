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


def fetch_page(url: str) -> tuple:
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

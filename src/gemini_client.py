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

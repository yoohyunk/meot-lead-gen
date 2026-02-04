import argparse
import logging
from src.models import get_unscored_businesses, update_business_score, update_business_contact
from src.analyzer import analyze_website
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

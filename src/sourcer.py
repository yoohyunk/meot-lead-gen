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

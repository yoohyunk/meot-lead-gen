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

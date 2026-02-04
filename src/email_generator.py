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


def get_recommended_services(breakdown: dict) -> list:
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


def format_services_list(services: list) -> str:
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

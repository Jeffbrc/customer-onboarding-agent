"""
STEP 2 — ESCALATE
Checks the parsed customer for flags that need human attention
before proceeding with automated onboarding.
"""

import logging

from models import Customer

logger = logging.getLogger(__name__)

# Companies that trigger a CEO/BD notification
STRATEGIC_KEYWORDS = [
    "roche", "novartis", "pfizer", "merck", "bayer", "johnson", "abbvie",
    "astrazeneca", "sanofi", "gsk", "glaxo", "lilly", "boehringer", "lonza",
    "amgen", "biogen", "regeneron", "moderna", "biontech", "gilead",
]


def check_flags(customer: Customer) -> list[str]:
    """Return a list of escalation flags. Empty list = proceed normally."""
    flags: list[str] = []

    # 1. Large pharma or strategic account
    company_lower = customer.company.lower()
    for keyword in STRATEGIC_KEYWORDS:
        if keyword in company_lower:
            flags.append(
                f"STRATEGIC ACCOUNT — {customer.company} is a major pharma company. "
                f"Notify CEO/BD lead before responding."
            )
            break

    # 2. Missing critical contact info — can't onboard without an email
    if not customer.contact_email:
        flags.append(
            "Missing contact email — cannot send welcome email. "
            "Reply manually to collect it."
        )

    # 3. Missing project details — incomplete brief
    critical_missing = [f for f in customer.missing_fields if f in ("protein_target", "company")]
    if critical_missing:
        flags.append(
            f"Incomplete inquiry — missing: {', '.join(critical_missing)}. "
            f"Send a follow-up form to collect missing information."
        )

    # 4. Urgent timeline
    timeline_lower = customer.timeline.lower()
    urgent_words = ["asap", "urgent", "immediately", "this week", "next week", "end of month"]
    if any(w in timeline_lower for w in urgent_words):
        flags.append(
            f"Urgent timeline: '{customer.timeline}' — prioritise response within 24 hours."
        )

    # 5. Low confidence extraction
    if customer.confidence == "low":
        flags.append(
            "Low-confidence extraction — Claude was uncertain about some fields. "
            "Review the customer profile manually before sending the welcome email."
        )

    if flags:
        logger.warning(
            "Escalation: %d flag(s) for %r", len(flags), customer.company or "Unknown"
        )

    return flags


def print_escalation(customer: Customer, flags: list[str]) -> None:
    print("\n" + "━" * 55)
    print("⚠️  ESCALATION — REVIEW BEFORE PROCEEDING")
    print("━" * 55)
    print(f"Company  : {customer.company or 'Unknown'}")
    print(f"Contact  : {customer.contact_name} <{customer.contact_email}>")
    print(f"Tier     : {customer.tier.upper()}")
    print(f"Project  : {customer.project_type}")
    print()
    print("Flags:")
    for flag in flags:
        print(f"  ⚠  {flag}")
    print("━" * 55)

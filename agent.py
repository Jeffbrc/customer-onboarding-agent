"""
Customer Onboarding Agent — Adaptyv Bio
Orchestrator: parse inquiry → escalate check → draft emails → log to Notion CRM.

Usage:
    python agent.py <inquiry_file.txt>
    python agent.py sample_inquiry.txt
"""

import logging
import os
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from draft_welcome import (
    draft_followup_email,
    draft_welcome_email,
    followup_subject,
    welcome_subject,
)
from escalate import check_flags, print_escalation
from log import log_customer_to_notion
from models import Customer
from parse_inquiry import parse_inquiry

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def run(inquiry_text: str, client: anthropic.Anthropic) -> Customer:
    """Run the full onboarding pipeline on a raw inquiry string."""

    # ── Step 1: Parse ─────────────────────────────────────────────────────────
    print("\n[1/4] Parsing inquiry …")
    customer = parse_inquiry(inquiry_text, client)
    print(f"  ✓ {customer.company or 'Unknown'} — {customer.project_type}")
    print(f"      Tier: {customer.tier.upper()}  |  Priority: {customer.priority.upper()}")
    if customer.missing_fields:
        print(f"      Missing: {', '.join(customer.missing_fields)}")

    # ── Step 2: Escalation check ───────────────────────────────────────────────
    print("\n[2/4] Checking escalation flags …")
    flags = check_flags(customer)
    if flags:
        customer.needs_escalation = True
        customer.escalation_flags = flags
        print_escalation(customer, flags)
    else:
        print("  ✓ No escalation flags — proceeding normally")

    # ── Step 3: Draft emails ───────────────────────────────────────────────────
    print("\n[3/4] Drafting emails …")
    w_subject = welcome_subject(customer)
    w_body = draft_welcome_email(customer, client)
    print(f"  ✓ Welcome email drafted  |  Subject: {w_subject}")

    f_subject = ""
    f_body = ""
    if customer.missing_fields:
        f_subject = followup_subject(customer)
        f_body = draft_followup_email(customer, client)
        print(f"  ✓ Follow-up email drafted  |  Subject: {f_subject}")

    # ── Step 4: Log to Notion CRM ─────────────────────────────────────────────
    print("\n[4/4] Logging to Notion CRM …")
    log_customer_to_notion(
        customer,
        welcome_email_body=w_body,
        welcome_subject=w_subject,
        followup_body=f_body,
        followup_subject=f_subject,
    )

    # ── Summary ────────────────────────────────────────────────────────────────
    print("\n" + "━" * 55)
    print("ONBOARDING COMPLETE")
    print("━" * 55)
    print(f"Company    : {customer.company or 'Unknown'}")
    print(f"Contact    : {customer.contact_name} <{customer.contact_email}>")
    print(f"Tier       : {customer.tier.upper()}")
    print(f"Project    : {customer.project_type}")
    print(f"Escalation : {'YES — review required' if customer.needs_escalation else 'None'}")
    print(f"Emails     : welcome{'  +  follow-up' if f_body else ''}")
    print("━" * 55 + "\n")

    return customer


def main() -> None:
    if len(sys.argv) < 2:
        print(f"Usage: python {Path(__file__).name} <inquiry_file.txt>")
        sys.exit(1)

    inquiry_path = Path(sys.argv[1])
    if not inquiry_path.exists():
        logger.error("File not found: %s", inquiry_path)
        sys.exit(1)

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        logger.error("ANTHROPIC_API_KEY not set in environment")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key, max_retries=3)

    try:
        inquiry_text = inquiry_path.read_text(encoding="utf-8")
    except OSError as exc:
        logger.error("Cannot read inquiry file: %s", exc)
        sys.exit(1)

    print(f"\nProcessing inquiry: {inquiry_path.name}")
    run(inquiry_text, client)


if __name__ == "__main__":
    main()

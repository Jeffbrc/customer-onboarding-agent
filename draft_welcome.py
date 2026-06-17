"""
STEP 3 — DRAFT WELCOME EMAIL
Claude writes a personalised welcome email and a follow-up
question email (if information is missing).
"""

import logging

import anthropic

from models import Customer

logger = logging.getLogger(__name__)

WELCOME_PROMPT = """You are the business development team at Adaptyv Bio, a protein engineering
startup at EPFL Innovation Park, Lausanne, Switzerland. We specialise in AI-driven protein
design, antibody engineering, and high-throughput protein screening using nanofluidics.

A new customer has made an inquiry. Write a warm, professional welcome email.

Customer details:
- Company: {company}
- Contact: {contact_name} ({contact_role})
- Project type: {project_type}
- Protein / Target: {protein_target}
- Application: {application}
- Timeline: {timeline}
- Budget: {budget_range}

The email should:
1. Thank them for reaching out to Adaptyv Bio
2. Briefly confirm we understand their need (reference their specific protein/project)
3. Outline the next steps (NDA signing → discovery call → project scoping)
4. Propose a 30-minute discovery call this week or next
5. Mention our team's expertise (AI protein design, nanofluidic screening at EPFL)

Tone: professional, enthusiastic, startup energy. Not corporate.
Sign off as: Business Development Team, Adaptyv Bio SA

Return ONLY the email body. No subject line."""

FOLLOWUP_PROMPT = """You are the business development team at Adaptyv Bio (protein engineering, EPFL Lausanne).

A customer inquiry is missing some key information. Write a short, friendly follow-up email
asking for the missing details. Do not make it feel like a form.

Customer: {contact_name} at {company}
Missing information: {missing_fields}

Keep it under 150 words. Warm and human, not robotic.
Sign off as: Business Development Team, Adaptyv Bio SA

Return ONLY the email body. No subject line."""


def draft_welcome_email(customer: Customer, client: anthropic.Anthropic) -> str:
    """Draft a personalised welcome email for a new customer.

    Returns the email body as plain text.
    Raises:
        anthropic.APIError: on API failures.
    """
    logger.debug("Drafting welcome email for %r", customer.company)

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=700,
        messages=[{
            "role": "user",
            "content": WELCOME_PROMPT.format(
                company=customer.company or "your company",
                contact_name=customer.contact_name or "there",
                contact_role=customer.contact_role or "",
                project_type=customer.project_type,
                protein_target=customer.protein_target or "your target protein",
                application=customer.application,
                timeline=customer.timeline or "not specified",
                budget_range=customer.budget_range or "to be discussed",
            ),
        }],
    )

    return message.content[0].text.strip()


def draft_followup_email(customer: Customer, client: anthropic.Anthropic) -> str:
    """Draft a follow-up email asking for missing information.

    Returns the email body as plain text.
    Raises:
        anthropic.APIError: on API failures.
    """
    logger.debug("Drafting follow-up email for %r (missing: %s)", customer.company, customer.missing_fields)

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        messages=[{
            "role": "user",
            "content": FOLLOWUP_PROMPT.format(
                contact_name=customer.contact_name or "there",
                company=customer.company or "your company",
                missing_fields=", ".join(customer.missing_fields),
            ),
        }],
    )

    return message.content[0].text.strip()


def welcome_subject(customer: Customer) -> str:
    return f"Welcome to Adaptyv Bio — {customer.project_type} Inquiry"


def followup_subject(customer: Customer) -> str:
    return f"Re: Your Inquiry — A Few Quick Questions | Adaptyv Bio"

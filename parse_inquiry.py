"""
STEP 1 — PARSE INQUIRY
Reads a raw customer inquiry (email, form, or note) and uses Claude
to extract structured customer and project information.
"""

import json
import logging

import anthropic

from models import Customer

logger = logging.getLogger(__name__)

PROMPT = """You are an assistant at Adaptyv Bio, a protein engineering startup at EPFL Lausanne.
A new customer inquiry has arrived. Extract all available information from the text below.

Inquiry:
{inquiry_text}

Return ONLY this JSON structure:
{{
  "company": "customer company name or empty string",
  "contact_name": "full name or empty string",
  "contact_email": "email address or empty string",
  "contact_role": "their job title or empty string",
  "project_type": "one of: Protein Design / Antibody Engineering / Protein Screening / Protein Optimisation / Structural Analysis / Other",
  "protein_target": "what protein, antibody, or target they mention, or empty string",
  "application": "one of: Therapeutic / Diagnostic / Research Tool / Industrial / Unknown",
  "timeline": "their stated timeline or deadline, or empty string",
  "budget_range": "any budget or price range mentioned, or empty string",
  "tier": "one of: strategic / standard / academic — strategic = large pharma or well-funded biotech, academic = university or research institute",
  "priority": "one of: high / medium / low — high if urgent timeline or large company",
  "missing_fields": ["list of important fields that were NOT found in the inquiry"],
  "confidence": "high or medium or low — your confidence in the extraction"
}}

missing_fields should include any of: company, contact_name, contact_email, protein_target, timeline, budget_range
that are absent or unclear in the inquiry."""


def parse_inquiry(text: str, client: anthropic.Anthropic) -> Customer:
    """Use Claude to extract a structured Customer object from raw inquiry text.

    Raises:
        ValueError: if Claude returns unparseable JSON.
        anthropic.APIError: on API failures (after SDK retries).
    """
    logger.debug("Parsing inquiry (%d chars)", len(text))

    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=800,
        messages=[{"role": "user", "content": PROMPT.format(inquiry_text=text[:5000])}],
    )

    raw = message.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw[raw.index("\n") + 1:]
    if raw.endswith("```"):
        raw = raw[:raw.rfind("```")]

    try:
        data = json.loads(raw.strip())
    except json.JSONDecodeError as exc:
        raise ValueError(f"Claude returned non-JSON: {raw[:200]!r}") from exc

    customer = Customer(
        company=str(data.get("company", "")),
        contact_name=str(data.get("contact_name", "")),
        contact_email=str(data.get("contact_email", "")),
        contact_role=str(data.get("contact_role", "")),
        project_type=str(data.get("project_type", "Other")),
        protein_target=str(data.get("protein_target", "")),
        application=str(data.get("application", "Unknown")),
        timeline=str(data.get("timeline", "")),
        budget_range=str(data.get("budget_range", "")),
        tier=str(data.get("tier", "standard")),
        priority=str(data.get("priority", "medium")),
        missing_fields=list(data.get("missing_fields", [])),
        confidence=str(data.get("confidence", "medium")),
    )

    logger.info(
        "Parsed inquiry: company=%r tier=%r priority=%r missing=%s",
        customer.company, customer.tier, customer.priority, customer.missing_fields,
    )
    return customer

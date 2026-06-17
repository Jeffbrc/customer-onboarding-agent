"""
LOGGING — NOTION
Creates a customer profile page and onboarding checklist in Notion.
All data goes into page body blocks (compatible with ntn_* tokens).
"""

import logging
import os
from datetime import date

from models import Customer

logger = logging.getLogger(__name__)

ONBOARDING_CHECKLIST = [
    "Send welcome email",
    "Send NDA for signing (DocuSign or email attachment)",
    "Schedule 30-minute discovery call",
    "Complete project scoping document",
    "Assign project scientist / manager",
    "Create project folder (shared drive)",
    "Send project proposal and pricing",
    "Receive signed proposal / PO",
    "Kickoff meeting",
]


def _block_heading(text: str, level: int = 2) -> dict:
    return {
        "object": "block", "type": f"heading_{level}",
        f"heading_{level}": {"rich_text": [{"type": "text", "text": {"content": text}}]},
    }


def _block_bullet(label: str, value: str) -> dict:
    return {
        "object": "block", "type": "bulleted_list_item",
        "bulleted_list_item": {"rich_text": [
            {"type": "text", "text": {"content": label + "  "}, "annotations": {"bold": True}},
            {"type": "text", "text": {"content": value or "—"}},
        ]},
    }


def _block_todo(text: str, checked: bool = False) -> dict:
    return {
        "object": "block", "type": "to_do",
        "to_do": {
            "checked": checked,
            "rich_text": [{"type": "text", "text": {"content": text}}],
        },
    }


def _block_callout(text: str, emoji: str, color: str) -> dict:
    return {
        "object": "block", "type": "callout",
        "callout": {
            "icon": {"type": "emoji", "emoji": emoji},
            "color": color,
            "rich_text": [{"type": "text", "text": {"content": text}}],
        },
    }


def _block_divider() -> dict:
    return {"object": "block", "type": "divider", "divider": {}}


def _block_code(text: str) -> dict:
    return {
        "object": "block", "type": "code",
        "code": {
            "language": "plain text",
            "rich_text": [{"type": "text", "text": {"content": text}}],
        },
    }


def log_customer_to_notion(
    customer: Customer,
    welcome_email_body: str,
    welcome_subject: str,
    followup_body: str = "",
    followup_subject: str = "",
) -> bool:
    """Create a customer onboarding page in the Notion CRM database."""
    db_id = os.environ.get("NOTION_CRM_DB_ID")
    if not db_id:
        logger.warning("NOTION_CRM_DB_ID not set — skipping Notion log")
        return False

    try:
        from notion_client import Client
        notion = Client(auth=os.environ["NOTION_API_KEY"])

        tier_emoji = {"strategic": "⭐", "standard": "✅", "academic": "🎓"}.get(customer.tier, "✅")
        priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(customer.priority, "🟡")
        status = "⚠️ Needs Review" if customer.needs_escalation else "🆕 New — Ready to Onboard"

        blocks: list[dict] = [
            _block_callout(
                f"{tier_emoji} {customer.tier.upper()} account   |   "
                f"{priority_emoji} {customer.priority.upper()} priority   |   "
                f"{status}",
                emoji=tier_emoji,
                color="yellow_background" if customer.needs_escalation else "blue_background",
            ),
            _block_divider(),
            _block_heading("Contact", 2),
            _block_bullet("Company", customer.company),
            _block_bullet("Name", customer.contact_name),
            _block_bullet("Email", customer.contact_email),
            _block_bullet("Role", customer.contact_role),
            _block_divider(),
            _block_heading("Project", 2),
            _block_bullet("Type", customer.project_type),
            _block_bullet("Target", customer.protein_target),
            _block_bullet("Application", customer.application),
            _block_bullet("Timeline", customer.timeline),
            _block_bullet("Budget", customer.budget_range),
            _block_bullet("Logged", date.today().isoformat()),
        ]

        # Escalation flags
        if customer.needs_escalation and customer.escalation_flags:
            flags_text = "\n".join(f"• {f}" for f in customer.escalation_flags)
            blocks.append(_block_callout(
                f"Action required:\n{flags_text}",
                emoji="⚠️", color="red_background",
            ))

        # Missing fields warning
        if customer.missing_fields:
            blocks.append(_block_callout(
                f"Missing information: {', '.join(customer.missing_fields)}. "
                f"Send follow-up email (drafted below).",
                emoji="❓", color="orange_background",
            ))

        # Onboarding checklist
        blocks += [
            _block_divider(),
            _block_heading("Onboarding Checklist", 2),
        ]
        for task in ONBOARDING_CHECKLIST:
            blocks.append(_block_todo(task, checked=False))

        # Welcome email draft
        blocks += [
            _block_divider(),
            _block_heading("Welcome Email (Ready to Send)", 2),
            _block_bullet("To", customer.contact_email or "—"),
            _block_bullet("Subject", welcome_subject),
            _block_code(welcome_email_body),
        ]

        # Follow-up email (if needed)
        if followup_body:
            blocks += [
                _block_divider(),
                _block_heading("Follow-up Email (Missing Info)", 2),
                _block_bullet("Subject", followup_subject),
                _block_code(followup_body),
            ]

        title = f"{customer.company or 'Unknown'} — {customer.project_type} — {date.today().isoformat()}"
        page_icon = "⭐" if customer.tier == "strategic" else "⚠️" if customer.needs_escalation else "🆕"

        notion.pages.create(
            parent={"database_id": db_id},
            icon={"type": "emoji", "emoji": page_icon},
            properties={"Name": {"title": [{"type": "text", "text": {"content": title}}]}},
            children=blocks,
        )

        logger.info("Customer logged to Notion: %r", title)
        print(f"  ✓ Logged to Notion → CRM: {title}")
        return True

    except Exception as exc:
        logger.warning("Notion log failed: %s", exc)
        print(f"  ⚠  Notion logging failed: {exc}")
        return False

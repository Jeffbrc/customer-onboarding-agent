"""
Shared data models for the Customer Onboarding Agent.
"""

from dataclasses import dataclass, field


@dataclass
class Customer:
    """A new customer who has submitted an inquiry."""

    # Contact
    company: str
    contact_name: str
    contact_email: str
    contact_role: str       # e.g. "CSO", "Scientist", "Procurement"

    # Project
    project_type: str       # e.g. "Protein Design", "Antibody Engineering", "Screening"
    protein_target: str     # what protein or target they need
    application: str        # therapeutic, diagnostic, research tool, industrial
    timeline: str           # e.g. "3 months", "Q4 2026", "ASAP"
    budget_range: str       # e.g. "CHF 50k-100k", "< CHF 20k", "TBD"

    # Classification (set by agent)
    tier: str = "standard"              # "strategic", "standard", "academic"
    priority: str = "medium"            # "high", "medium", "low"
    nda_required: bool = True           # default: always require NDA
    missing_fields: list[str] = field(default_factory=list)
    confidence: str = "medium"

    # Flags (set by escalation step)
    needs_escalation: bool = False
    escalation_flags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "company": self.company,
            "contact_name": self.contact_name,
            "contact_email": self.contact_email,
            "contact_role": self.contact_role,
            "project_type": self.project_type,
            "protein_target": self.protein_target,
            "application": self.application,
            "timeline": self.timeline,
            "budget_range": self.budget_range,
            "tier": self.tier,
            "priority": self.priority,
            "nda_required": self.nda_required,
            "missing_fields": self.missing_fields,
            "confidence": self.confidence,
            "needs_escalation": self.needs_escalation,
            "escalation_flags": self.escalation_flags,
        }

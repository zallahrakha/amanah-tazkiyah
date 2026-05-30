"""Module 1: halal_assessor.

Cause-level halal screening. Sits in Phase 1; runs in parallel with
the other Phase-1 modules. No retrieval needed for clear-positive
cases (prompt allows citing LG T&S standards as the operational basis).
"""
from __future__ import annotations

from app.engine.claude_client import complete_structured
from app.engine.prompts import HALAL_SYSTEM
from app.models.schema import CampaignIntake, Citation, HalalAssessment


def _format_intake(intake: CampaignIntake) -> str:
    return intake.model_dump_json(indent=2)


def _format_references(refs: list[Citation] | None) -> str:
    if not refs:
        return "(no retrieved references — cite LG Trust & Safety standards)"
    parts: list[str] = []
    for r in refs:
        parts.append(
            f"- {r.source_id} ({r.source_title}, {r.section or 'n/a'}):"
            f"\n  {r.quote!r}\n  relevance: {r.relevance_note}"
        )
    return "\n".join(parts)


async def run(
    intake: CampaignIntake,
    references: list[Citation] | None = None,
) -> HalalAssessment:
    user_message = (
        "<campaign_intake>\n"
        f"{_format_intake(intake)}\n"
        "</campaign_intake>\n\n"
        "<retrieved_references>\n"
        f"{_format_references(references)}\n"
        "</retrieved_references>"
    )
    return await complete_structured(
        response_model=HalalAssessment,
        system=HALAL_SYSTEM,
        user_message=user_message,
    )


__all__ = ["run"]

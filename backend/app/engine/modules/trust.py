"""Module 3: trust_assessor.

Organizer history, sanctions context, charity-partner status and any
similar past-fraud campaigns are assembled by the orchestration layer
(from mock_data / DB) and passed in as already-formatted context blocks.
"""
from __future__ import annotations

from app.engine.claude_client import complete_structured
from app.engine.prompts import TRUST_SYSTEM
from app.models.schema import CampaignIntake, TrustAssessment


async def run(
    intake: CampaignIntake,
    *,
    organizer_history: str,
    sanctions_context: str,
    similar_past_campaigns: str = "(none)",
) -> TrustAssessment:
    user_message = (
        "<campaign_intake>\n"
        f"{intake.model_dump_json(indent=2)}\n"
        "</campaign_intake>\n\n"
        "<organizer_history>\n"
        f"{organizer_history}\n"
        "</organizer_history>\n\n"
        "<sanctions_context>\n"
        f"{sanctions_context}\n"
        "</sanctions_context>\n\n"
        "<similar_past_campaigns>\n"
        f"{similar_past_campaigns}\n"
        "</similar_past_campaigns>"
    )
    return await complete_structured(
        response_model=TrustAssessment,
        system=TRUST_SYSTEM,
        user_message=user_message,
    )


__all__ = ["run"]

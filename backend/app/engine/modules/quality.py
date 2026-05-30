"""Module 4: content_quality_assessor.

Completeness scoring plus the high-leverage mixed-eligibility detection
that produces LaunchGood's template-wording suggestion (see C002).
"""
from __future__ import annotations

from app.engine.claude_client import complete_structured
from app.engine.prompts import QUALITY_SYSTEM
from app.models.schema import CampaignIntake, ContentQuality


async def run(
    intake: CampaignIntake,
    *,
    guidelines: str = "(LG campaign guidelines not retrieved)",
    mixed_eligibility_policy: str = "(LG mixed-eligibility policy not retrieved)",
) -> ContentQuality:
    user_message = (
        "<campaign_intake>\n"
        f"{intake.model_dump_json(indent=2)}\n"
        "</campaign_intake>\n\n"
        "<launchgood_guidelines>\n"
        f"{guidelines}\n"
        "</launchgood_guidelines>\n\n"
        "<launchgood_mixed_eligibility_policy>\n"
        f"{mixed_eligibility_policy}\n"
        "</launchgood_mixed_eligibility_policy>"
    )
    return await complete_structured(
        response_model=ContentQuality,
        system=QUALITY_SYSTEM,
        user_message=user_message,
    )


__all__ = ["run"]

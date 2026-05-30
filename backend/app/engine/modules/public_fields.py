"""Module 9: public_field_generator (Haiku, derivation only).

Derives the donor-facing fields from the completed assessments. These
are functions of the underlying assessments, never independent reasoning
(CLAUDE.md principle 4) — so they cannot drift from what the engine
decided.
"""
from __future__ import annotations

from pydantic import BaseModel, Field

from app.config import settings
from app.engine.claude_client import complete_structured
from app.engine.prompts import PUBLIC_FIELDS_SYSTEM
from app.models.schema import (
    CampaignIntake,
    LGZakatDonorToggle,
    RoutingRecommendation,
    ZakatAssessment,
)


class PublicFields(BaseModel):
    # No hard max_length: Haiku occasionally overshoots the "under 200 chars"
    # guidance, and a cosmetic cap shouldn't fail the whole campaign. We
    # truncate defensively after derivation instead.
    public_summary: str
    public_zakat_badge_eligible: bool
    public_donor_toggles: list[LGZakatDonorToggle]


def _truncate(text: str, limit: int = 200) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" .,;:") + "…"


async def run(
    intake: CampaignIntake,
    *,
    zakat: ZakatAssessment,
    routing: RoutingRecommendation,
    has_pending_info_request: bool,
) -> PublicFields:
    user_message = (
        f"<intake>{intake.model_dump_json()}</intake>\n"
        f"<zakat>{zakat.model_dump_json()}</zakat>\n"
        f"<routing>{routing.model_dump_json()}</routing>\n"
        f"<has_pending_info_request>{has_pending_info_request}</has_pending_info_request>"
    )
    result = await complete_structured(
        response_model=PublicFields,
        system=PUBLIC_FIELDS_SYSTEM,
        user_message=user_message,
        model=settings.anthropic_model_haiku,
        max_tokens=512,
    )
    result.public_summary = _truncate(result.public_summary)
    return result


__all__ = ["run", "PublicFields"]

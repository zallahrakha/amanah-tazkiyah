"""Module 5: cluster_analyzer.

Crisis-surge dedup and similarity. The orchestration layer supplies the
candidate similar campaigns; in the prototype these come from metadata
matching (shared crisis keywords + region + time window) rather than
live vector search, since embeddings are deferred until a Voyage key is
present. The prompt is agnostic to how candidates were found.
"""
from __future__ import annotations

from app.engine.claude_client import complete_structured
from app.engine.prompts import CLUSTER_SYSTEM
from app.models.schema import CampaignIntake, ClusterAnalysis


async def run(
    intake: CampaignIntake,
    *,
    similar_campaigns: str = "(no similar campaigns found)",
) -> ClusterAnalysis:
    user_message = (
        "<campaign_intake>\n"
        f"{intake.model_dump_json(indent=2)}\n"
        "</campaign_intake>\n\n"
        "<similar_campaigns_from_vector_search>\n"
        f"{similar_campaigns}\n"
        "</similar_campaigns_from_vector_search>"
    )
    return await complete_structured(
        response_model=ClusterAnalysis,
        system=CLUSTER_SYSTEM,
        user_message=user_message,
    )


__all__ = ["run"]

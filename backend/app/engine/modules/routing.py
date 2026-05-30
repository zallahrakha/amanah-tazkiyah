"""Module 6: routing_recommender — Phase 2 synthesizer + auto-execute gate.

Reads all Phase 1 outputs and decides the routing action. The auto-
execute decision here is advisory; orchestration.py independently
re-checks the mechanical constants before any action fires (defense in
depth — CLAUDE.md principle 1 / gotcha #5).
"""
from __future__ import annotations

from app.engine.claude_client import complete_structured
from app.engine.prompts import ROUTING_SYSTEM
from app.models.schema import (
    CampaignIntake,
    ClusterAnalysis,
    ContentQuality,
    HalalAssessment,
    RoutingRecommendation,
    TrustAssessment,
    ZakatAssessment,
)


async def run(
    intake: CampaignIntake,
    *,
    halal: HalalAssessment,
    zakat: ZakatAssessment,
    trust: TrustAssessment,
    quality: ContentQuality,
    cluster: ClusterAnalysis,
) -> RoutingRecommendation:
    user_message = (
        f"<campaign_intake>{intake.model_dump_json()}</campaign_intake>\n"
        f"<halal_assessment>{halal.model_dump_json()}</halal_assessment>\n"
        f"<zakat_assessment>{zakat.model_dump_json()}</zakat_assessment>\n"
        f"<trust_assessment>{trust.model_dump_json()}</trust_assessment>\n"
        f"<content_quality>{quality.model_dump_json()}</content_quality>\n"
        f"<cluster_analysis>{cluster.model_dump_json()}</cluster_analysis>"
    )
    return await complete_structured(
        response_model=RoutingRecommendation,
        system=ROUTING_SYSTEM,
        user_message=user_message,
    )


__all__ = ["run"]

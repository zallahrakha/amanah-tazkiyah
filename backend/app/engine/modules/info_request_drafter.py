"""Module 7: info_request_drafter — Phase 3, conditional.

Runs when routing.action is draft_info_request or auto_info_request_sent.
Produces the PendingInfoRequest including the drafter's own
auto_send_eligible flag, which orchestration re-validates against the
mechanical constants before any auto-send.
"""
from __future__ import annotations

from app.engine.claude_client import complete_structured
from app.engine.prompts import INFO_REQUEST_DRAFTER_SYSTEM
from app.models.schema import (
    CampaignIntake,
    ClusterAnalysis,
    ContentQuality,
    HalalAssessment,
    PendingInfoRequest,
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
    routing: RoutingRecommendation,
    policy_excerpts: str = "(no policy excerpts retrieved)",
) -> PendingInfoRequest:
    phase1 = (
        f"<halal>{halal.model_dump_json()}</halal>\n"
        f"<zakat>{zakat.model_dump_json()}</zakat>\n"
        f"<trust>{trust.model_dump_json()}</trust>\n"
        f"<quality>{quality.model_dump_json()}</quality>\n"
        f"<cluster>{cluster.model_dump_json()}</cluster>"
    )
    user_message = (
        f"<campaign_intake>{intake.model_dump_json()}</campaign_intake>\n"
        f"<all_phase_1_outputs>\n{phase1}\n</all_phase_1_outputs>\n"
        f"<routing_recommendation>{routing.model_dump_json()}</routing_recommendation>\n"
        f"<launchgood_policy_excerpts>\n{policy_excerpts}\n</launchgood_policy_excerpts>"
    )
    return await complete_structured(
        response_model=PendingInfoRequest,
        system=INFO_REQUEST_DRAFTER_SYSTEM,
        user_message=user_message,
        max_tokens=4096,
    )


__all__ = ["run"]

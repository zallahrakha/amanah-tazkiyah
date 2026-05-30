"""Amanah Tazkiyah — Engine Orchestration.

LangGraph pipeline. Phase 1 modules run in parallel; Phase 2 synthesizes
the routing recommendation; Phase 3 conditionally drafts an info request;
the auto-execute dispatcher fires when the action is authorized.

Module run() signatures use a shared Anthropic client (claude_client),
so this layer threads context (assembled by retrieval.py) rather than a
client handle. The drafter's auto_send_eligible flag is re-validated
here against the mechanical constants — defense in depth (CLAUDE.md
principle 1 / gotcha #5).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal, Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from app.config import settings
from app.engine import retrieval
from app.engine.auto_execution import dispatch_auto_action
from app.engine.modules import (
    cluster,
    halal,
    info_request_drafter,
    info_response_validator,
    public_fields,
    quality,
    routing,
    trust,
    zakat,
)
from app.models.schema import (
    AUTO_ACTION_MIN_CONFIDENCE,
    AUTO_SEND_RECALL_MINUTES,
    MECHANICAL_INFO_REQUEST_RULES,
    CampaignIntake,
    CampaignIntelligenceRecord,
    CampaignState,
    PendingInfoRequest,
    ZakatAssessment,
)


# ============================================================
# Graph state
# ============================================================

class EngineState(TypedDict, total=False):
    intake: CampaignIntake
    halal: object
    zakat: object
    trust: object
    quality: object
    cluster: object
    routing: object
    pending_info_request: Optional[PendingInfoRequest]
    record: Optional[CampaignIntelligenceRecord]
    final_state: CampaignState


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ============================================================
# Phase 1 — parallel assessment nodes
# ============================================================

async def assess_halal(state: EngineState) -> EngineState:
    ctx = await retrieval.build_context_for_module("halal_assessor", state["intake"])
    return {"halal": await halal.run(state["intake"], **ctx)}


async def assess_zakat(state: EngineState) -> EngineState:
    intake = state["intake"]
    if not intake.zakat_requested:
        return {"zakat": ZakatAssessment(
            zakat_verifiable=False,
            applicable_donor_toggles=[],
            sadaqah_eligible=True,
            sadaqah_jariyah_eligible=False,
            reasoning="Zakat verification not requested by organizer.",
            citations=[],
            confidence=0.99,
        )}
    ctx = await retrieval.build_context_for_module("zakat_assessor", intake)
    return {"zakat": await zakat.run(intake, **ctx)}


async def assess_trust(state: EngineState) -> EngineState:
    ctx = await retrieval.build_context_for_module("trust_assessor", state["intake"])
    return {"trust": await trust.run(state["intake"], **ctx)}


async def assess_quality(state: EngineState) -> EngineState:
    ctx = await retrieval.build_context_for_module(
        "content_quality_assessor", state["intake"]
    )
    return {"quality": await quality.run(state["intake"], **ctx)}


async def analyze_cluster(state: EngineState) -> EngineState:
    ctx = await retrieval.build_context_for_module("cluster_analyzer", state["intake"])
    return {"cluster": await cluster.run(state["intake"], **ctx)}


# ============================================================
# Phase 2 — synthesizer
# ============================================================

async def recommend_routing(state: EngineState) -> EngineState:
    return {"routing": await routing.run(
        state["intake"],
        halal=state["halal"],
        zakat=state["zakat"],
        trust=state["trust"],
        quality=state["quality"],
        cluster=state["cluster"],
    )}


# ============================================================
# Phase 3 — conditional info-request drafting
# ============================================================

def needs_info_request(state: EngineState) -> Literal["draft", "skip"]:
    action = state["routing"].action
    if action in ("draft_info_request", "auto_info_request_sent"):
        return "draft"
    return "skip"


async def draft_info_request(state: EngineState) -> EngineState:
    ctx = await retrieval.build_context_for_module(
        "info_request_drafter", state["intake"]
    )
    result = await info_request_drafter.run(
        state["intake"],
        halal=state["halal"],
        zakat=state["zakat"],
        trust=state["trust"],
        quality=state["quality"],
        cluster=state["cluster"],
        routing=state["routing"],
        **ctx,
    )

    # Defense in depth: re-validate the drafter's auto_send_eligible
    # against the mechanical constants. The constants are the gate, not
    # the model's flag (CLAUDE.md gotcha #5).
    if result.auto_send_eligible:
        all_rules_mechanical = all(
            r in MECHANICAL_INFO_REQUEST_RULES for r in result.triggered_by_rules
        ) and len(result.triggered_by_rules) > 0
        confidence_floor_ok = all(
            getattr(state[k], "confidence", 1.0) >= AUTO_ACTION_MIN_CONFIDENCE
            for k in ("halal", "zakat", "trust", "quality")
            if state.get(k) is not None
        )
        routing_auto = (
            state["routing"].auto_executable
            and state["routing"].action == "auto_info_request_sent"
        )
        if not (all_rules_mechanical and confidence_floor_ok and routing_auto):
            result.auto_send_eligible = False
            result.auto_send_reasoning = (
                "Drafter proposed auto-send but post-check failed: "
                f"all_rules_mechanical={all_rules_mechanical}, "
                f"confidence_floor_ok={confidence_floor_ok}, "
                f"routing_auto={routing_auto}. Routing to operator draft review."
            )

    return {"pending_info_request": result}


# ============================================================
# Finalization
# ============================================================

_ACTION_TO_STATE: dict[str, CampaignState] = {
    "auto_approved": "auto_approved",
    "auto_rejected": "auto_rejected",
    "auto_info_request_sent": "awaiting_organizer_info_auto_sent",
    "draft_info_request": "awaiting_operator_draft_review",
    "zakat_team_review": "awaiting_zakat_team",
    "senior_scholar_review": "awaiting_senior_scholar",
    "payments_compliance_review": "awaiting_payments_compliance",
}


def _final_state(action: str, pending: Optional[PendingInfoRequest]) -> CampaignState:
    # An auto-send that was downgraded by the defense-in-depth check
    # becomes an operator draft review instead of an autonomous send.
    if action == "auto_info_request_sent" and pending and not pending.auto_send_eligible:
        return "awaiting_operator_draft_review"
    return _ACTION_TO_STATE.get(action, "awaiting_operator_review")


async def finalize_record(state: EngineState) -> EngineState:
    intake = state["intake"]
    routing_a = state["routing"]
    pending = state.get("pending_info_request")
    final_state = _final_state(routing_a.action, pending)

    public = await public_fields.run(
        intake,
        zakat=state["zakat"],
        routing=routing_a,
        has_pending_info_request=pending is not None,
    )

    record = CampaignIntelligenceRecord(
        campaign_id=intake.campaign_id,
        intake_snapshot=intake,
        generated_at=_now(),
        engine_version=settings.engine_version,
        state=final_state,
        state_updated_at=_now(),
        halal=state["halal"],
        zakat=state["zakat"],
        trust=state["trust"],
        quality=state["quality"],
        cluster=state["cluster"],
        routing=routing_a,
        pending_info_request=pending,
        info_response_history=[],
        reassignment_history=[],
        public_summary=public.public_summary,
        public_zakat_badge_eligible=public.public_zakat_badge_eligible,
        public_donor_toggles=public.public_donor_toggles,
    )
    return {"record": record, "final_state": final_state}


# ============================================================
# Auto-execute dispatcher
# ============================================================

async def execute_auto_actions(state: EngineState) -> EngineState:
    record = state["record"]
    if not record.routing.auto_executable:
        return {"record": record}

    # An auto-send downgraded by the defense-in-depth check must not fire.
    if (
        record.routing.action == "auto_info_request_sent"
        and record.pending_info_request
        and not record.pending_info_request.auto_send_eligible
    ):
        return {"record": record}

    await dispatch_auto_action(record)

    if (
        record.routing.action == "auto_info_request_sent"
        and record.pending_info_request
    ):
        now = _now()
        record.pending_info_request.auto_sent_at = now
        record.pending_info_request.recall_deadline = now + timedelta(
            minutes=AUTO_SEND_RECALL_MINUTES
        )

    return {"record": record}


# ============================================================
# Build the graph
# ============================================================

def build_engine_graph():
    graph = StateGraph(EngineState)

    graph.add_node("halal", assess_halal)
    graph.add_node("zakat", assess_zakat)
    graph.add_node("trust", assess_trust)
    graph.add_node("quality", assess_quality)
    graph.add_node("cluster_analysis", analyze_cluster)
    graph.add_node("routing", recommend_routing)
    graph.add_node("info_request", draft_info_request)
    graph.add_node("finalize", finalize_record)
    graph.add_node("auto_execute", execute_auto_actions)

    for node in ("halal", "zakat", "trust", "quality", "cluster_analysis"):
        graph.add_edge(START, node)
        graph.add_edge(node, "routing")

    graph.add_conditional_edges(
        "routing",
        needs_info_request,
        {"draft": "info_request", "skip": "finalize"},
    )
    graph.add_edge("info_request", "finalize")
    graph.add_edge("finalize", "auto_execute")
    graph.add_edge("auto_execute", END)

    return graph.compile()


_compiled_graph = build_engine_graph()


# ============================================================
# Public entry points
# ============================================================

async def process_intake(intake: CampaignIntake) -> CampaignIntelligenceRecord:
    """Run the full engine pipeline on a campaign intake. Auto-actions
    (if authorized) have already fired by the time this returns."""
    final = await _compiled_graph.ainvoke({"intake": intake})
    return final["record"]


async def validate_organizer_response(
    *,
    pending_request: PendingInfoRequest,
    organizer_message: Optional[str],
    attachments: str,
    current_record: CampaignIntelligenceRecord,
):
    """Run the response validator, apply dotted-path field updates, and
    advance the campaign state."""
    response = await info_response_validator.run(
        pending_request,
        organizer_message=organizer_message or "(no message)",
        attachments=attachments,
    )

    updated = _apply_record_updates(current_record, response)

    if response.follow_up_request:
        response.follow_up_request.auto_send_eligible = False  # follow-ups never auto-send
        updated.pending_info_request = response.follow_up_request
        updated.state = "awaiting_operator_decision"
    elif response.overall_status == "complete":
        updated.pending_info_request = None
        updated.state = "awaiting_operator_review"
    else:
        updated.state = "awaiting_operator_decision"

    updated.info_response_history.append(response)
    updated.state_updated_at = _now()
    return response, updated


def _apply_record_updates(record: CampaignIntelligenceRecord, response):
    data = record.model_dump()
    for item in response.items_received:
        for path, value in (item.record_field_updates or {}).items():
            _set_nested(data, path.split("."), value)
    return CampaignIntelligenceRecord(**data)


def _set_nested(d: dict, keys: list[str], value) -> None:
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    d[keys[-1]] = value


__all__ = ["process_intake", "validate_organizer_response"]

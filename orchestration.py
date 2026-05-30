"""
Amanah Tazkiyah — Engine Orchestration

LangGraph-based pipeline. Phase 1 modules run in parallel; Phase 2
synthesizes; Phase 3 conditionally drafts an info request; auto-execute
dispatcher fires when applicable.

Drop into backend/app/engine/orchestration.py and wire to FastAPI
endpoints in app/api/campaigns.py.
"""

from __future__ import annotations
import asyncio
from datetime import datetime, timedelta, timezone
from typing import TypedDict, Optional, Literal

from langgraph.graph import StateGraph, END, START
from anthropic import AsyncAnthropic

from app.models.schema import (
    CampaignIntake,
    CampaignIntelligenceRecord,
    HalalAssessment,
    ZakatAssessment,
    TrustAssessment,
    ContentQuality,
    ClusterAnalysis,
    RoutingRecommendation,
    PendingInfoRequest,
    CampaignState,
    MECHANICAL_INFO_REQUEST_RULES,
    AUTO_ACTION_MIN_CONFIDENCE,
    AUTO_SEND_RECALL_MINUTES,
)
from app.engine.modules import (
    halal,
    zakat,
    trust,
    quality,
    cluster,
    routing,
    info_request_drafter,
    public_fields,
)
from app.engine.auto_execution import dispatch_auto_action
from app.engine.retrieval import build_context_for_module
from app.config import settings


# ============================================================
# Graph state
# ============================================================

class EngineState(TypedDict, total=False):
    """State threaded through the LangGraph. Modules write their
    outputs into this dict; the synthesizer reads them all."""
    intake: CampaignIntake

    # Phase 1 outputs (set by parallel nodes)
    halal: Optional[HalalAssessment]
    zakat: Optional[ZakatAssessment]
    trust: Optional[TrustAssessment]
    quality: Optional[ContentQuality]
    cluster: Optional[ClusterAnalysis]

    # Phase 2 output
    routing: Optional[RoutingRecommendation]

    # Phase 3 output (conditional)
    pending_info_request: Optional[PendingInfoRequest]

    # Finalized record + state
    record: Optional[CampaignIntelligenceRecord]
    final_state: CampaignState


# ============================================================
# Anthropic client (shared across modules)
# ============================================================

_client: Optional[AsyncAnthropic] = None


def get_claude_client() -> AsyncAnthropic:
    global _client
    if _client is None:
        _client = AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    return _client


# ============================================================
# Phase 1 — parallel assessment nodes
# ============================================================

async def assess_halal(state: EngineState) -> EngineState:
    """Halal compliance assessment. Reads campaign intake + retrieved
    fiqh-on-causes context."""
    ctx = await build_context_for_module(
        module="halal_assessor",
        intake=state["intake"],
    )
    result = await halal.run(
        client=get_claude_client(),
        intake=state["intake"],
        retrieved_context=ctx,
    )
    return {"halal": result}


async def assess_zakat(state: EngineState) -> EngineState:
    """Zakat assessment aligned with LaunchGood's published policy.
    Heaviest module — pins the full LG Zakat Policy and retrieves
    madhhab-specific references for contested categories."""
    intake = state["intake"]

    # Short-circuit: if zakat not requested, return trivial result
    if not intake.zakat_requested:
        return {"zakat": ZakatAssessment(
            zakat_verifiable=False,
            applicable_donor_toggles=[],
            sadaqah_eligible=True,
            sadaqah_jariyah_eligible=False,  # default; module would refine
            reasoning="Zakat verification not requested by organizer.",
            citations=[],
            confidence=0.99,
        )}

    ctx = await build_context_for_module(
        module="zakat_assessor",
        intake=intake,
    )
    result = await zakat.run(
        client=get_claude_client(),
        intake=intake,
        retrieved_context=ctx,
    )
    return {"zakat": result}


async def assess_trust(state: EngineState) -> EngineState:
    """Trust + fraud signals + sanctions screening."""
    ctx = await build_context_for_module(
        module="trust_assessor",
        intake=state["intake"],
    )
    result = await trust.run(
        client=get_claude_client(),
        intake=state["intake"],
        organizer_history=ctx["organizer_history"],
        sanctions_context=ctx["sanctions_context"],
        similar_past_campaigns=ctx["similar_past_campaigns"],
    )
    return {"trust": result}


async def assess_quality(state: EngineState) -> EngineState:
    """Content quality + mixed-eligibility detection."""
    ctx = await build_context_for_module(
        module="content_quality_assessor",
        intake=state["intake"],
    )
    result = await quality.run(
        client=get_claude_client(),
        intake=state["intake"],
        retrieved_context=ctx,
    )
    return {"quality": result}


async def analyze_cluster(state: EngineState) -> EngineState:
    """Crisis-surge cluster detection + duplicate analysis."""
    ctx = await build_context_for_module(
        module="cluster_analyzer",
        intake=state["intake"],
    )
    result = await cluster.run(
        client=get_claude_client(),
        intake=state["intake"],
        similar_campaigns=ctx["similar_campaigns_from_vector_search"],
    )
    return {"cluster": result}


# ============================================================
# Phase 2 — synthesizer
# ============================================================

async def recommend_routing(state: EngineState) -> EngineState:
    """Synthesizes Phase 1 outputs into the routing recommendation.
    Critically: determines auto_executable + auto_execution_reasoning."""
    result = await routing.run(
        client=get_claude_client(),
        intake=state["intake"],
        halal=state["halal"],
        zakat=state["zakat"],
        trust=state["trust"],
        quality=state["quality"],
        cluster=state["cluster"],
    )
    return {"routing": result}


# ============================================================
# Phase 3 — conditional info-request drafting
# ============================================================

def needs_info_request(state: EngineState) -> Literal["draft", "skip"]:
    """Conditional edge: should we draft an info request?
    Two cases trigger drafting:
    1. routing.action == 'draft_info_request' (human will review)
    2. routing.action == 'auto_info_request_sent' (engine will send)
    """
    action = state["routing"].action
    if action in ("draft_info_request", "auto_info_request_sent"):
        return "draft"
    return "skip"


async def draft_info_request(state: EngineState) -> EngineState:
    """Generate the PendingInfoRequest with structured items and a
    draft message. Sets auto_send_eligible based on mechanical-rules check."""
    ctx = await build_context_for_module(
        module="info_request_drafter",
        intake=state["intake"],
        triggered_rules_hint=_extract_triggered_rules(state),
    )
    result = await info_request_drafter.run(
        client=get_claude_client(),
        intake=state["intake"],
        halal=state["halal"],
        zakat=state["zakat"],
        trust=state["trust"],
        quality=state["quality"],
        cluster=state["cluster"],
        routing=state["routing"],
        retrieved_context=ctx,
    )

    # Sanity-check the drafter's auto_send_eligible against the policy
    # constants — defense in depth. If the drafter said True but the
    # rules don't all pass our gate, override to False.
    if result.auto_send_eligible:
        all_rules_mechanical = all(
            r in MECHANICAL_INFO_REQUEST_RULES
            for r in result.triggered_by_rules
        )
        confidence_floor_ok = all(
            getattr(state[k], "confidence", 1.0) >= AUTO_ACTION_MIN_CONFIDENCE
            for k in ("halal", "zakat", "trust", "quality")
            if state.get(k) is not None
        )
        if not (all_rules_mechanical and confidence_floor_ok):
            # Override — keep the drafted content but mark as needing operator
            result.auto_send_eligible = False
            result.auto_send_reasoning = (
                "Drafter proposed auto-send but post-check failed: "
                f"all_rules_mechanical={all_rules_mechanical}, "
                f"confidence_floor_ok={confidence_floor_ok}. "
                "Routing to operator draft review."
            )

    return {"pending_info_request": result}


def _extract_triggered_rules(state: EngineState) -> list[str]:
    """Infer which policy rules fired from Phase 1 outputs. The
    drafter prompt also derives this, but pre-computing helps the
    retrieval pull relevant policy text."""
    rules = []
    intake = state["intake"]
    trust_a = state["trust"]
    quality_a = state["quality"]
    zakat_a = state["zakat"]

    # Personal + high-risk + no partner
    if (
        intake.fundraiser_type == "personal"
        and any(s.signal_type == "personal_fundraiser_high_risk_region_no_partner"
                for s in trust_a.fraud_signals)
    ):
        rules.append("lg_personal_fundraiser_high_risk_region_requires_partner")

    # Organization without registration doc
    if (
        intake.fundraiser_type == "organization"
        and not intake.organization_registration_doc_url
    ):
        rules.append("lg_organization_requires_registration_doc")

    # Mixed eligibility detected
    if quality_a.has_mixed_eligibility:
        rules.append("lg_mixed_eligibility_template_wording")

    # Sanctions corridor flagged
    if (
        trust_a.sanctions_screening_required
        and trust_a.sanctions_screening_result == "flagged"
    ):
        rules.append("lg_sanctions_corridor_requires_payments_compliance_docs")

    # Missing intake fields
    if quality_a.missing_fields:
        if "amount_breakdown" in quality_a.missing_fields:
            rules.append("lg_content_quality_amount_breakdown_specificity")
        if "beneficiary_description" in quality_a.missing_fields:
            rules.append("lg_content_quality_beneficiary_specificity")
        # ... add others per the mock data scenarios

    # Zakat-specific specificity
    if (
        zakat_a.zakat_verifiable is False
        and zakat_a.zakat_requested
        and "beneficiary_country" in (quality_a.missing_fields or [])
    ):
        rules.append("lg_zakat_beneficiary_country_unspecified")

    return rules


# ============================================================
# Finalization — assemble the record + set state
# ============================================================

async def finalize_record(state: EngineState) -> EngineState:
    """Build the CampaignIntelligenceRecord. Derive public-facing fields.
    Determine the final campaign state based on routing decision."""
    intake = state["intake"]

    # Determine state from routing
    routing_a = state["routing"]
    if routing_a.action == "auto_approved":
        final_state = "auto_approved"
    elif routing_a.action == "auto_rejected":
        final_state = "auto_rejected"
    elif routing_a.action == "auto_info_request_sent":
        final_state = "awaiting_organizer_info_auto_sent"
    elif routing_a.action == "draft_info_request":
        final_state = "awaiting_operator_draft_review"
    elif routing_a.action == "zakat_team_review":
        final_state = "awaiting_zakat_team"
    elif routing_a.action == "senior_scholar_review":
        final_state = "awaiting_senior_scholar"
    elif routing_a.action == "payments_compliance_review":
        final_state = "awaiting_payments_compliance"
    else:
        final_state = "awaiting_operator_review"

    # Derive public fields via Haiku
    public = await public_fields.run(
        client=get_claude_client(),
        intake=intake,
        halal=state["halal"],
        zakat=state["zakat"],
        routing=routing_a,
    )

    record = CampaignIntelligenceRecord(
        campaign_id=intake.campaign_id,
        intake_snapshot=intake,
        generated_at=datetime.now(timezone.utc),
        engine_version=settings.ENGINE_VERSION,
        state=final_state,
        state_updated_at=datetime.now(timezone.utc),
        halal=state["halal"],
        zakat=state["zakat"],
        trust=state["trust"],
        quality=state["quality"],
        cluster=state["cluster"],
        routing=routing_a,
        pending_info_request=state.get("pending_info_request"),
        info_response_history=[],
        reassignment_history=[],
        public_summary=public["public_summary"],
        public_zakat_badge_eligible=public["public_zakat_badge_eligible"],
        public_donor_toggles=public["public_donor_toggles"],
    )
    return {"record": record, "final_state": final_state}


# ============================================================
# Auto-execute dispatcher
# ============================================================

async def execute_auto_actions(state: EngineState) -> EngineState:
    """If the record indicates auto_executable, fire the action.
    Sends the info request, marks campaign approved/rejected, etc.
    Logs to auto_decision_audit. Sets recall_deadline on auto-sends."""
    record = state["record"]
    if not record.routing.auto_executable:
        return state

    await dispatch_auto_action(record)

    # If this was an auto-send, populate timestamps
    if record.routing.action == "auto_info_request_sent" and record.pending_info_request:
        now = datetime.now(timezone.utc)
        record.pending_info_request.auto_sent_at = now
        record.pending_info_request.recall_deadline = now + timedelta(
            minutes=AUTO_SEND_RECALL_MINUTES
        )

    return {"record": record}


# ============================================================
# Build the graph
# ============================================================

def build_engine_graph() -> StateGraph:
    """Construct the LangGraph state machine. Returns a compiled graph
    ready to be invoked with an intake."""
    graph = StateGraph(EngineState)

    # Phase 1 — parallel
    graph.add_node("halal", assess_halal)
    graph.add_node("zakat", assess_zakat)
    graph.add_node("trust", assess_trust)
    graph.add_node("quality", assess_quality)
    graph.add_node("cluster_analysis", analyze_cluster)

    # Phase 2 — synthesizer
    graph.add_node("routing", recommend_routing)

    # Phase 3 — conditional drafter
    graph.add_node("info_request", draft_info_request)

    # Finalization
    graph.add_node("finalize", finalize_record)

    # Auto-execution
    graph.add_node("auto_execute", execute_auto_actions)

    # Edges: START → all 5 Phase 1 modules in parallel
    graph.add_edge(START, "halal")
    graph.add_edge(START, "zakat")
    graph.add_edge(START, "trust")
    graph.add_edge(START, "quality")
    graph.add_edge(START, "cluster_analysis")

    # All Phase 1 modules → routing (LangGraph waits for all)
    graph.add_edge("halal", "routing")
    graph.add_edge("zakat", "routing")
    graph.add_edge("trust", "routing")
    graph.add_edge("quality", "routing")
    graph.add_edge("cluster_analysis", "routing")

    # Routing → conditional: info_request or skip to finalize
    graph.add_conditional_edges(
        "routing",
        needs_info_request,
        {
            "draft": "info_request",
            "skip": "finalize",
        },
    )

    # Info request → finalize
    graph.add_edge("info_request", "finalize")

    # Finalize → auto-execute (no-op if not auto_executable)
    graph.add_edge("finalize", "auto_execute")

    # Auto-execute → END
    graph.add_edge("auto_execute", END)

    return graph.compile()


# Compile once at module load (the graph is stateless)
_compiled_graph = build_engine_graph()


# ============================================================
# Public entry point
# ============================================================

async def process_intake(intake: CampaignIntake) -> CampaignIntelligenceRecord:
    """Run the full engine pipeline on a campaign intake.
    Returns the finalized intelligence record (and any auto-actions
    have already been executed if applicable).
    
    This is the function the FastAPI POST /campaigns endpoint calls.
    """
    initial_state: EngineState = {"intake": intake}
    final_state = await _compiled_graph.ainvoke(initial_state)
    return final_state["record"]


# ============================================================
# Response validation (separate entry point)
# ============================================================

async def validate_organizer_response(
    *,
    pending_request: PendingInfoRequest,
    organizer_message: Optional[str],
    received_items: list,  # list of {item_type, content, document_id?}
    current_record: CampaignIntelligenceRecord,
):
    """Called when an organizer responds to an info request.
    Runs the info_response_validator module, updates the record's
    field updates, and decides whether a follow-up is needed.
    
    Returns the InfoResponse and an updated record.
    """
    from app.engine.modules import info_response_validator

    response = await info_response_validator.run(
        client=get_claude_client(),
        original_request=pending_request,
        organizer_message=organizer_message,
        received_items=received_items,
    )

    # Apply field updates to the record (dotted-path)
    updated_record = _apply_record_updates(current_record, response)

    # If a follow-up is drafted, attach it
    if response.follow_up_request:
        updated_record.pending_info_request = response.follow_up_request
        # Follow-ups never auto-send; always go to operator
        response.follow_up_request.auto_send_eligible = False
        updated_record.state = "awaiting_operator_decision"
    elif response.overall_status == "complete":
        # All required items satisfied → route to standard review
        updated_record.state = "awaiting_operator_review"
        # Could re-run routing recommender here for fresh assessment
    else:
        updated_record.state = "awaiting_operator_decision"

    updated_record.info_response_history.append(response)
    updated_record.state_updated_at = datetime.now(timezone.utc)

    return response, updated_record


def _apply_record_updates(
    record: CampaignIntelligenceRecord,
    response,
) -> CampaignIntelligenceRecord:
    """Apply dotted-path field updates from each ReceivedItem to the
    intelligence record. E.g.,
        {"trust.beneficiary_verification": "partial"}
    sets record.trust.beneficiary_verification = "partial".
    """
    # Operate on a copy
    data = record.model_dump()
    for item in response.items_received:
        for path, value in (item.record_field_updates or {}).items():
            _set_nested(data, path.split("."), value)
    return CampaignIntelligenceRecord(**data)


def _set_nested(d: dict, keys: list[str], value):
    """Set a nested dict value via dotted path."""
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    d[keys[-1]] = value


# ============================================================
# Notes for the implementer
# ============================================================

# 1. The Phase 1 modules write their outputs to the state via return
#    values. LangGraph merges these into the shared state dict. The
#    routing module then sees all of them.
#
# 2. The conditional edge after routing branches based on whether an
#    info request is needed. This is determined by the action enum,
#    NOT by recomputing the rules — the routing recommender is the
#    single source of truth for the decision.
#
# 3. The drafter's auto_send_eligible is sanity-checked in
#    draft_info_request() — defense in depth against prompt drift.
#    The constants in schema.py are the actual gate.
#
# 4. The auto_execute node runs unconditionally but is a no-op when
#    routing.auto_executable is False. This keeps the graph simple.
#
# 5. For testing: each module exposes a `run()` async function that
#    can be called directly without invoking the graph. The eval set
#    runner uses these.
#
# 6. Concurrency: ainvoke runs Phase 1 modules truly concurrently via
#    asyncio gather. Wall clock is bounded by the slowest module
#    (typically zakat at 4-5 seconds because of the large pinned policy).

"""
Amanah Tazkiyah — Campaign Intelligence Engine
Schema definitions for the LaunchGood Applied AI Engineer prototype.

Aligned with LaunchGood's published policies:
- launchgood.com/zakatpolicy (effective 2025-02-24)
- LaunchGood Support Center: campaign requirements, review process,
  zakat verification, age guidelines, ads compliance requirements

Design principles:
1. Every assessment carries citations + confidence — surfaces decide
   independently what to display vs. gate.
2. Mechanical policy decisions auto-execute (engine acts, logs,
   reversible). Judgment-required decisions stay human.
3. Zakat taxonomy mirrors LaunchGood's five verifiable donor-preference
   categories.
4. Routing lanes match LaunchGood's actual review teams.
5. Both organizer and operator surfaces consume the same
   CampaignState — single source of truth for "where is this now."
6. Public-facing fields are derived from underlying assessments —
   never separately reasoned — so they cannot drift.
"""

from datetime import datetime
from typing import Literal, Optional
from pydantic import BaseModel, Field


# ============================================================
# AUTO-EXECUTION POLICY (mechanical-rule constants)
# ============================================================

# Rules that, when triggered, produce info requests the engine can
# auto-send without human review. The required items and message
# template are fully determined by LaunchGood policy.
MECHANICAL_INFO_REQUEST_RULES: frozenset[str] = frozenset({
    "lg_personal_fundraiser_high_risk_region_requires_partner",
    "lg_organization_requires_registration_doc",
    "lg_fundraising_for_other_requires_next_of_kin_attestation",
    "lg_sanctions_corridor_requires_payments_compliance_docs",
    "lg_missing_required_intake_fields",
    "lg_mixed_eligibility_template_wording",
    "lg_zakat_beneficiary_country_unspecified",
    "lg_zakat_beneficiary_count_unspecified",
})

# Confidence floor for any auto-action
AUTO_ACTION_MIN_CONFIDENCE: float = 0.90

# Recall window after auto-send (organizer email link goes dead if
# operator recalls within this window)
AUTO_SEND_RECALL_MINUTES: int = 30

# Auto-send rate limit per organizer (prevents engine from spamming)
MAX_AUTO_SENDS_PER_ORGANIZER_PER_DAY: int = 1


# ============================================================
# CAMPAIGN STATE — single source of truth, visible to both surfaces
# ============================================================

CampaignState = Literal[
    "submitted",                              # just arrived
    "engine_analyzing",                       # phase 1+2 in flight
    "auto_approved",                          # engine acted, live
    "auto_rejected",                          # engine acted, with appeal path
    "awaiting_organizer_info_auto_sent",      # mechanical IR sent, awaiting response
    "awaiting_operator_draft_review",         # judgment IR drafted, pending operator
    "awaiting_organizer_info_human_sent",     # operator approved IR, sent, awaiting
    "response_received_validating",           # organizer responded, engine running validator
    "awaiting_operator_decision",             # response validated, operator's call
    "awaiting_operator_review",               # standard review queue
    "awaiting_payments_compliance",
    "awaiting_zakat_team",
    "awaiting_senior_scholar",
    "approved",
    "rejected",
]

# States that should appear in the operator's actionable queue
OPERATOR_QUEUE_STATES: frozenset[str] = frozenset({
    "awaiting_operator_draft_review",
    "awaiting_operator_decision",
    "awaiting_operator_review",
    "awaiting_payments_compliance",
    "awaiting_zakat_team",
    "awaiting_senior_scholar",
})

# States that are passive (engine handling, awaiting organizer)
PASSIVE_STATES: frozenset[str] = frozenset({
    "engine_analyzing",
    "awaiting_organizer_info_auto_sent",
    "awaiting_organizer_info_human_sent",
    "response_received_validating",
})

# Terminal states
TERMINAL_STATES: frozenset[str] = frozenset({
    "auto_approved", "auto_rejected", "approved", "rejected",
})


# ============================================================
# CITATION & EVIDENCE
# ============================================================

class Citation(BaseModel):
    source_id: str
    source_title: str
    section: Optional[str] = None
    quote: str
    relevance_note: str


# ============================================================
# INTAKE — mirrors LaunchGood.com/create exactly
# ============================================================

FundraiserType = Literal[
    "personal", "organization", "existing_charity",
]

SupportedCurrency = Literal[
    "USD", "AUD", "CAD", "SGD", "NZD", "GBP", "EUR", "MYR",
]


class StorySections(BaseModel):
    who_you_are: str
    what_you_are_fundraising_for: str
    amount_breakdown: str
    delivery_mechanism: str
    beneficiary_description: str


class CampaignIntake(BaseModel):
    campaign_id: str
    submitted_at: datetime
    fundraiser_type: FundraiserType
    bank_country: str
    location_of_impact: str
    goal_amount: float
    currency: SupportedCurrency
    title: str = Field(max_length=100)
    tagline: str = Field(max_length=160)
    category: str
    end_date: datetime
    feature_image_url: Optional[str] = None
    story: StorySections

    zakat_requested: bool = False
    requested_zakat_category: Optional[str] = None
    zakat_funds_use_description: Optional[str] = None

    organization_registration_doc_url: Optional[str] = None
    organization_website: Optional[str] = None
    organization_social_links: list[str] = []

    next_of_kin_attestation_url: Optional[str] = None
    next_of_kin_id_url: Optional[str] = None
    charity_partner_id: Optional[str] = None

    expedited_review_requested: bool = False


# ============================================================
# HALAL COMPLIANCE
# ============================================================

class HalalAssessment(BaseModel):
    status: Literal["clear", "questionable", "non_compliant", "out_of_scope"]
    reasoning: str
    citations: list[Citation]
    confidence: float = Field(ge=0.0, le=1.0)
    requires_scholar_review: bool


# ============================================================
# ZAKAT — aligned to LaunchGood's actual policy taxonomy
# ============================================================

LGZakatDonorToggle = Literal[
    "poor_and_needy", "community_welfare", "new_muslims",
    "religious_support", "non_muslims",
]

ZakatExclusionReason = Literal[
    "community_project_no_direct_individual_ownership",
    "general_dawah_no_specific_individuals",
    "military_funding",
    "traveler_category_not_verified",
    "captivity_category_obsolete",
    "third_party_debt_not_verified",
    "zakat_collector_only_no_other_recipients",
    "non_muslim_recipients_in_poor_needy_category",
    "insufficient_specificity_for_verification",
]

MadhhabPosition = Literal["agrees", "disagrees", "conditional", "silent"]


class MadhhabBreakdown(BaseModel):
    hanafi: MadhhabPosition
    maliki: MadhhabPosition
    shafii: MadhhabPosition
    hanbali: MadhhabPosition
    notes: str


class ZakatAssessment(BaseModel):
    zakat_verifiable: bool
    applicable_donor_toggles: list[LGZakatDonorToggle]
    quranic_category: Optional[Literal[
        "poor_and_needy", "mu_allafa_al_qulub", "fi_sabilillah", "gharimin",
    ]] = None
    madhhab_breakdown: Optional[MadhhabBreakdown] = None
    exclusion_reasons: list[ZakatExclusionReason] = []
    sadaqah_eligible: bool = True
    sadaqah_jariyah_eligible: bool
    reasoning: str
    citations: list[Citation]
    confidence: float = Field(ge=0.0, le=1.0)


# ============================================================
# TRUST & FRAUD
# ============================================================

class FraudSignal(BaseModel):
    signal_type: str
    severity: Literal["low", "medium", "high"]
    evidence: str
    related_record_ids: list[str]


class TrustAssessment(BaseModel):
    organizer_trust_score: float = Field(ge=0.0, le=1.0)
    organizer_history_summary: str
    fraud_signals: list[FraudSignal]
    beneficiary_verification: Literal["verified", "partial", "unverified"]
    beneficiary_evidence: str
    sanctions_screening_required: bool
    sanctions_screening_result: Optional[
        Literal["clear", "flagged", "blocked"]
    ] = None
    confidence: float = Field(ge=0.0, le=1.0, default=0.90)


# ============================================================
# CONTENT QUALITY
# ============================================================

class ContentQuality(BaseModel):
    completeness_score: float = Field(ge=0.0, le=1.0)
    missing_fields: list[str]
    vague_areas: list[str]
    suggested_improvements: list[str]
    has_mixed_eligibility: bool
    mixed_eligibility_template_suggested: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0, default=0.90)


# ============================================================
# CLUSTER / DUPLICATE ANALYSIS
# ============================================================

class SimilarCampaign(BaseModel):
    campaign_id: str
    similarity_score: float = Field(ge=0.0, le=1.0)
    similarity_reasoning: str
    suggested_action: Literal[
        "independent", "consolidate", "investigate_duplicate"
    ]


class ClusterAnalysis(BaseModel):
    cluster_id: Optional[str] = None
    cluster_theme: Optional[str] = None
    similar_campaigns: list[SimilarCampaign] = []
    consolidation_recommendation: Optional[str] = None


# ============================================================
# INFO REQUEST LOOP — now with auto-send support
# ============================================================

InfoRequestItemType = Literal[
    "organizer_id_doc",
    "charity_partner_attestation",
    "next_of_kin_attestation",
    "next_of_kin_id",
    "beneficiary_country",
    "beneficiary_count_and_profile",
    "medical_loan_amount",
    "dawah_target_audience",
    "organization_registration_doc",
    "prior_work_evidence_high_risk_area",
    "fund_distribution_breakdown",
    "mixed_eligibility_wording_revision",
    "category_reclassification",
    "sales_report",
    "active_website_evidence",
    "active_social_evidence",
]


class InfoRequestItem(BaseModel):
    item_type: InfoRequestItemType
    description: str
    why_needed: str
    accepts_formats: list[str]
    required: bool


class PendingInfoRequest(BaseModel):
    request_id: str
    triggered_by_rules: list[str]
    items: list[InfoRequestItem]
    draft_message: str
    estimated_review_time_saved_hours: float

    # Auto-send fields
    auto_send_eligible: bool                       # all rules mechanical + conf >= 0.90
    auto_send_reasoning: str                       # why eligible or why not
    auto_sent_at: Optional[datetime] = None        # populated when actually sent
    recall_deadline: Optional[datetime] = None     # auto_sent_at + 30 min
    is_followup: bool = False                      # True if this is a follow-up to an earlier IR


class ReceivedItem(BaseModel):
    item_type: InfoRequestItemType
    content_summary: str
    validation_status: Literal[
        "satisfies", "partial", "insufficient", "wrong_type"
    ]
    validation_reasoning: str
    record_field_updates: dict


class InfoResponse(BaseModel):
    request_id: str
    submitted_at: datetime
    items_received: list[ReceivedItem]
    organizer_message: Optional[str] = None
    overall_status: Literal["complete", "partial", "still_insufficient"]
    follow_up_request: Optional[PendingInfoRequest] = None


# ============================================================
# ROUTING — with auto-execute support
# ============================================================

RoutingAction = Literal[
    "auto_approved",                # engine approved; campaign live
    "auto_rejected",                # engine rejected; appeal path open
    "auto_info_request_sent",       # engine sent IR; awaiting response
    "standard_review",
    "expedited_review",
    "high_risk_review",
    "senior_scholar_review",
    "zakat_team_review",
    "payments_compliance_review",
    "draft_info_request",           # judgment IR; needs operator approval
    "reject",                       # operator should reject
]

AssignedTeam = Literal[
    "engine_autonomous",            # no human assignment (auto-execute)
    "trust_safety_standard",
    "trust_safety_high_risk",
    "zakat_experts_team",
    "payments_compliance",
    "senior_scholar_panel",
    "awaiting_organizer",
]


class RoutingRecommendation(BaseModel):
    action: RoutingAction
    priority: Literal["low", "medium", "high", "urgent"]
    assigned_team: AssignedTeam
    reasoning: str
    estimated_human_review_minutes: float

    # Auto-execution
    auto_executable: bool                          # safe to execute without human
    auto_execution_reasoning: str                  # why eligible or why not
    auto_executed_at: Optional[datetime] = None    # populated when actually executed


# ============================================================
# REASSIGNMENT AUDIT (replaces "override engine" with structured event)
# ============================================================

class ReassignmentEvent(BaseModel):
    timestamp: datetime
    operator_id: str
    from_team: AssignedTeam
    to_team: AssignedTeam
    reason: str                                    # operator-provided explanation


# ============================================================
# THE RECORD — single artifact the engine emits per campaign
# ============================================================

class CampaignIntelligenceRecord(BaseModel):
    campaign_id: str
    intake_snapshot: CampaignIntake
    generated_at: datetime
    engine_version: str

    # Unified state visible to both organizer and operator surfaces
    state: CampaignState
    state_updated_at: datetime

    halal: HalalAssessment
    zakat: ZakatAssessment
    trust: TrustAssessment
    quality: ContentQuality
    cluster: ClusterAnalysis
    routing: RoutingRecommendation

    pending_info_request: Optional[PendingInfoRequest] = None
    info_response_history: list[InfoResponse] = []

    # Audit trail for any operator reassignments
    reassignment_history: list[ReassignmentEvent] = []

    # Derived donor-facing fields (never separately reasoned)
    public_summary: str
    public_zakat_badge_eligible: bool
    public_donor_toggles: list[LGZakatDonorToggle]

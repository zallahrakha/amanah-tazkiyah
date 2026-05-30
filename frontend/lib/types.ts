// TypeScript mirrors of the backend Pydantic models (app/models/schema.py).
// Kept structural — the API returns CampaignIntelligenceRecord JSON.

export type CampaignState =
  | "submitted"
  | "engine_analyzing"
  | "auto_approved"
  | "auto_rejected"
  | "awaiting_organizer_info_auto_sent"
  | "awaiting_operator_draft_review"
  | "awaiting_organizer_info_human_sent"
  | "response_received_validating"
  | "awaiting_operator_decision"
  | "awaiting_operator_review"
  | "awaiting_payments_compliance"
  | "awaiting_zakat_team"
  | "awaiting_senior_scholar"
  | "approved"
  | "rejected";

export type FundraiserType = "personal" | "organization" | "existing_charity";

export type LGZakatDonorToggle =
  | "poor_and_needy"
  | "community_welfare"
  | "new_muslims"
  | "religious_support"
  | "non_muslims";

export type RoutingAction =
  | "auto_approved"
  | "auto_rejected"
  | "auto_info_request_sent"
  | "standard_review"
  | "expedited_review"
  | "high_risk_review"
  | "senior_scholar_review"
  | "zakat_team_review"
  | "payments_compliance_review"
  | "draft_info_request"
  | "reject";

export type AssignedTeam =
  | "engine_autonomous"
  | "trust_safety_standard"
  | "trust_safety_high_risk"
  | "zakat_experts_team"
  | "payments_compliance"
  | "senior_scholar_panel"
  | "awaiting_organizer";

export type Priority = "low" | "medium" | "high" | "urgent";

export interface Citation {
  source_id: string;
  source_title: string;
  section: string | null;
  quote: string;
  relevance_note: string;
}

export interface StorySections {
  who_you_are: string;
  what_you_are_fundraising_for: string;
  amount_breakdown: string;
  delivery_mechanism: string;
  beneficiary_description: string;
}

export interface CampaignIntake {
  campaign_id: string;
  submitted_at: string;
  fundraiser_type: FundraiserType;
  bank_country: string;
  location_of_impact: string;
  goal_amount: number;
  currency: string;
  title: string;
  tagline: string;
  category: string;
  end_date: string;
  feature_image_url: string | null;
  story: StorySections;
  zakat_requested: boolean;
  requested_zakat_category: string | null;
  zakat_funds_use_description: string | null;
  organization_registration_doc_url: string | null;
  organization_website: string | null;
  organization_social_links: string[];
  next_of_kin_attestation_url: string | null;
  next_of_kin_id_url: string | null;
  charity_partner_id: string | null;
  expedited_review_requested: boolean;
}

export interface HalalAssessment {
  status: "clear" | "questionable" | "non_compliant" | "out_of_scope";
  reasoning: string;
  citations: Citation[];
  confidence: number;
  requires_scholar_review: boolean;
}

export type MadhhabPosition = "agrees" | "disagrees" | "conditional" | "silent";

export interface MadhhabBreakdown {
  hanafi: MadhhabPosition;
  maliki: MadhhabPosition;
  shafii: MadhhabPosition;
  hanbali: MadhhabPosition;
  notes: string;
}

export interface ZakatAssessment {
  zakat_verifiable: boolean;
  applicable_donor_toggles: LGZakatDonorToggle[];
  quranic_category: string | null;
  madhhab_breakdown: MadhhabBreakdown | null;
  exclusion_reasons: string[];
  sadaqah_eligible: boolean;
  sadaqah_jariyah_eligible: boolean;
  reasoning: string;
  citations: Citation[];
  confidence: number;
}

export interface FraudSignal {
  signal_type: string;
  severity: "low" | "medium" | "high";
  evidence: string;
  related_record_ids: string[];
}

export interface TrustAssessment {
  organizer_trust_score: number;
  organizer_history_summary: string;
  fraud_signals: FraudSignal[];
  beneficiary_verification: "verified" | "partial" | "unverified";
  beneficiary_evidence: string;
  sanctions_screening_required: boolean;
  sanctions_screening_result: "clear" | "flagged" | "blocked" | null;
  confidence: number;
}

export interface ContentQuality {
  completeness_score: number;
  missing_fields: string[];
  vague_areas: string[];
  suggested_improvements: string[];
  has_mixed_eligibility: boolean;
  mixed_eligibility_template_suggested: string | null;
  confidence: number;
}

export interface SimilarCampaign {
  campaign_id: string;
  similarity_score: number;
  similarity_reasoning: string;
  suggested_action: "independent" | "consolidate" | "investigate_duplicate";
}

export interface ClusterAnalysis {
  cluster_id: string | null;
  cluster_theme: string | null;
  similar_campaigns: SimilarCampaign[];
  consolidation_recommendation: string | null;
}

export interface RoutingRecommendation {
  action: RoutingAction;
  priority: Priority;
  assigned_team: AssignedTeam;
  reasoning: string;
  estimated_human_review_minutes: number;
  auto_executable: boolean;
  auto_execution_reasoning: string;
  auto_executed_at: string | null;
}

export interface InfoRequestItem {
  item_type: string;
  description: string;
  why_needed: string;
  accepts_formats: string[];
  required: boolean;
}

export interface PendingInfoRequest {
  request_id: string;
  triggered_by_rules: string[];
  items: InfoRequestItem[];
  draft_message: string;
  estimated_review_time_saved_hours: number;
  auto_send_eligible: boolean;
  auto_send_reasoning: string;
  auto_sent_at: string | null;
  recall_deadline: string | null;
  is_followup: boolean;
}

export interface ReceivedItem {
  item_type: string;
  content_summary: string;
  validation_status: "satisfies" | "partial" | "insufficient" | "wrong_type";
  validation_reasoning: string;
  record_field_updates: Record<string, unknown>;
}

export interface InfoResponse {
  request_id: string;
  submitted_at: string;
  items_received: ReceivedItem[];
  organizer_message: string | null;
  overall_status: "complete" | "partial" | "still_insufficient";
  follow_up_request: PendingInfoRequest | null;
}

export interface CampaignIntelligenceRecord {
  campaign_id: string;
  intake_snapshot: CampaignIntake;
  generated_at: string;
  engine_version: string;
  state: CampaignState;
  state_updated_at: string;
  halal: HalalAssessment;
  zakat: ZakatAssessment;
  trust: TrustAssessment;
  quality: ContentQuality;
  cluster: ClusterAnalysis;
  routing: RoutingRecommendation;
  pending_info_request: PendingInfoRequest | null;
  info_response_history: InfoResponse[];
  public_summary: string;
  public_zakat_badge_eligible: boolean;
  public_donor_toggles: LGZakatDonorToggle[];
}

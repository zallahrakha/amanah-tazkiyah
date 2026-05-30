// Enum → human label map. CLAUDE.md: no raw schema value (underscores)
// reaches the user. The operator voice is calm/editorial; the organizer
// voice is warm — surfaces pick the right map.

import type {
  AssignedTeam,
  CampaignState,
  LGZakatDonorToggle,
  Priority,
  RoutingAction,
} from "./types";

export const STATE_LABEL: Record<CampaignState, string> = {
  submitted: "Submitted",
  engine_analyzing: "Engine analyzing",
  auto_approved: "Auto-approved",
  auto_rejected: "Auto-rejected",
  awaiting_organizer_info_auto_sent: "Awaiting organizer · auto-sent",
  awaiting_operator_draft_review: "Draft awaiting your review",
  awaiting_organizer_info_human_sent: "Awaiting organizer",
  response_received_validating: "Validating response",
  awaiting_operator_decision: "Awaiting your decision",
  awaiting_operator_review: "Awaiting review",
  awaiting_payments_compliance: "Payments compliance",
  awaiting_zakat_team: "Zakat team",
  awaiting_senior_scholar: "Senior scholar",
  approved: "Approved",
  rejected: "Rejected",
};

// Warm, reassuring variants for the organizer surface.
export const STATE_LABEL_ORGANIZER: Partial<Record<CampaignState, string>> = {
  submitted: "Received",
  engine_analyzing: "Reviewing now",
  auto_approved: "Approved — you're live",
  awaiting_organizer_info_auto_sent: "We need a little more",
  awaiting_operator_draft_review: "Almost there",
  awaiting_organizer_info_human_sent: "We need a little more",
  response_received_validating: "Reviewing your reply",
  awaiting_operator_decision: "Final review",
  awaiting_operator_review: "Final review",
  approved: "Approved — you're live",
};

export const ACTION_LABEL: Record<RoutingAction, string> = {
  auto_approved: "Auto-approved",
  auto_rejected: "Auto-rejected",
  auto_info_request_sent: "Auto info request sent",
  standard_review: "Standard review",
  expedited_review: "Expedited review",
  high_risk_review: "High-risk review",
  senior_scholar_review: "Senior scholar review",
  zakat_team_review: "Zakat team review",
  payments_compliance_review: "Payments compliance review",
  draft_info_request: "Info request drafted",
  reject: "Recommend reject",
};

export const TEAM_LABEL: Record<AssignedTeam, string> = {
  engine_autonomous: "Engine (autonomous)",
  trust_safety_standard: "Trust & Safety",
  trust_safety_high_risk: "Trust & Safety · High-risk",
  zakat_experts_team: "Zakat Experts",
  payments_compliance: "Payments Compliance",
  senior_scholar_panel: "Senior Scholar Panel",
  awaiting_organizer: "Awaiting organizer",
};

export const PRIORITY_LABEL: Record<Priority, string> = {
  low: "Low",
  medium: "Medium",
  high: "High",
  urgent: "Urgent",
};

export const TOGGLE_LABEL: Record<LGZakatDonorToggle, string> = {
  poor_and_needy: "Poor & needy",
  community_welfare: "Community welfare",
  new_muslims: "New Muslims",
  religious_support: "Religious support",
  non_muslims: "Non-Muslims",
};

// Generic fallback: snake_case → Title Case for any value without a map.
export function humanize(value: string): string {
  return value
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

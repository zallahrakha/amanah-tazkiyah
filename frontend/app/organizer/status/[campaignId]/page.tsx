"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api";
import { Shell } from "@/components/ui/Shell";
import { Timeline } from "@/components/Timeline";
import { Button } from "@/components/ui/Button";
import { STATE_LABEL_ORGANIZER, TOGGLE_LABEL } from "@/lib/labels";
import { formatCurrency, formatDateTime } from "@/lib/format";
import type {
  CampaignIntelligenceRecord,
  CampaignState,
} from "@/lib/types";

// Warm interpretation of where the campaign sits, addressed to the organizer.
function warmStatus(state: CampaignState): {
  label: string;
  title: string;
  body: string;
  expectsAction: boolean;
} {
  const label = STATE_LABEL_ORGANIZER[state] ?? "In review";
  switch (state) {
    case "submitted":
    case "engine_analyzing":
    case "response_received_validating":
      return {
        label,
        title: "We received everything — we're with you",
        body: "Thank you for trusting us with this. We're looking over your fundraiser now — this usually takes just a moment. You don't need to do anything right now.",
        expectsAction: false,
      };
    case "auto_approved":
    case "approved":
      return {
        label,
        title: "You're live — may Allah accept it",
        body: "Your fundraiser is approved and now accepting donations. We're honoured to stand alongside you in this. You can share it with your community whenever you're ready.",
        expectsAction: false,
      };
    case "awaiting_organizer_info_auto_sent":
    case "awaiting_organizer_info_human_sent":
      return {
        label,
        title: "We need a little more to get you live",
        body: "You're almost there. There are just a couple of details we'd love to confirm so we can approve your fundraiser quickly. It only takes a few minutes.",
        expectsAction: true,
      };
    case "awaiting_operator_draft_review":
    case "awaiting_operator_decision":
    case "awaiting_operator_review":
    case "awaiting_payments_compliance":
    case "awaiting_zakat_team":
    case "awaiting_senior_scholar":
      return {
        label,
        title: "Almost there — a reviewer is taking a final look",
        body: "Everything is in. One of our team members is doing a final review now. We'll be back to you very soon — no further action is needed from you right now.",
        expectsAction: false,
      };
    case "rejected":
    case "auto_rejected":
      return {
        label: "We've reviewed your fundraiser",
        title: "Let's talk through this together",
        body: "We weren't able to approve this fundraiser as submitted. This isn't the end — please reach out and a member of our team will help you understand next steps.",
        expectsAction: false,
      };
    default:
      return {
        label,
        title: "We're with you",
        body: "We're reviewing your fundraiser and will keep you updated right here.",
        expectsAction: false,
      };
  }
}

function firstName(record: CampaignIntelligenceRecord): string | null {
  const who = record.intake_snapshot.story.who_you_are || "";
  // Patterns like "I am Aisha Bibi, a teacher..." → "Aisha".
  const m = who.match(/I am ([A-Z][a-z]+)/);
  if (m) return m[1];
  return null;
}

export default function StatusPage({
  params,
}: {
  params: { campaignId: string };
}) {
  const { campaignId } = params;
  const { data, isLoading, error } = useQuery({
    queryKey: ["campaign", campaignId],
    queryFn: () => api.campaign(campaignId),
    refetchInterval: 10_000,
  });

  if (isLoading) {
    return (
      <Shell opId="organizer · demo" crumbs={<span>Your fundraiser</span>}>
        <p className="text-ink-3 py-12">Loading your fundraiser…</p>
      </Shell>
    );
  }

  if (error || !data) {
    return (
      <Shell opId="organizer · demo" crumbs={<span>Your fundraiser</span>}>
        <div className="max-w-[560px] py-16 fade-up">
          <h1 className="font-display text-[28px] font-light mb-3">
            We couldn't find this fundraiser
          </h1>
          <p className="font-display italic text-[15px] text-ink-2">
            Please open this page from your fundraiser link, or{" "}
            <Link href="/organizer/create" className="text-accent-ink underline">
              start a new one
            </Link>
            .
          </p>
        </div>
      </Shell>
    );
  }

  const record = data;
  const intake = record.intake_snapshot;
  const status = warmStatus(record.state);
  const name = firstName(record);
  const info = record.pending_info_request;
  const showInfoCard = status.expectsAction && info;

  return (
    <Shell opId="organizer · demo" crumbs={<span>Your fundraiser</span>}>
      <div className="max-w-[920px] mx-auto">
        {/* Welcome */}
        <div className="font-display italic text-[14px] text-ink-3 mb-2 fade-up">
          {name ? `As-salamu alaykum, ${name} —` : "As-salamu alaykum —"}
        </div>

        {/* Campaign header */}
        <div className="mb-10 fade-up">
          <h1 className="font-display text-[42px] font-light leading-[1.1] tracking-[-0.025em] mb-5 max-w-[760px]">
            {intake.title}
          </h1>
          <div className="flex flex-wrap items-center gap-5 text-[13px] text-ink-2">
            <span className="flex items-baseline gap-1.5">
              <span className="text-ink-3 text-[12px]">Goal</span>
              <span className="mono text-[12px]">
                {formatCurrency(intake.goal_amount, intake.currency)}
              </span>
            </span>
            <span className="w-[3px] h-[3px] rounded-full bg-ink-4" />
            <span className="flex items-baseline gap-1.5">
              <span className="text-ink-3 text-[12px]">Submitted</span>
              <span className="mono text-[12px]">
                {formatDateTime(intake.submitted_at)}
              </span>
            </span>
            <span className="w-[3px] h-[3px] rounded-full bg-ink-4" />
            <span className="flex items-baseline gap-1.5">
              <span className="text-ink-3 text-[12px]">Status</span>
              <span className="mono text-[12px] text-accent-ink">
                {status.label}
              </span>
            </span>
          </div>
        </div>

        {/* Status card */}
        <div className="bg-ink text-bg rounded-sm px-9 py-8 mb-10 relative fade-up before:content-[''] before:absolute before:-top-px before:left-9 before:w-6 before:h-0.5 before:bg-accent">
          <div className="mono text-[11px] uppercase tracking-[0.1em] text-ink-4 mb-3 flex items-center gap-2.5">
            <span
              className="w-2 h-2 rounded-full bg-accent"
              style={{ animation: "pulse 2s infinite" }}
            />
            {status.label}
          </div>
          <div className="font-display italic text-[28px] font-light tracking-[-0.02em] mb-4">
            {status.title}
          </div>
          <div className="font-display italic text-[16px] leading-relaxed max-w-[640px] text-[rgba(250,247,241,0.88)]">
            {status.body}
          </div>
          <div className="mt-6 pt-5 border-t border-white/10 flex justify-between items-center gap-4">
            <div className="mono text-[11px] text-ink-4">
              All updates appear here. We'll also email you.
            </div>
          </div>
        </div>

        {/* Timeline */}
        <Timeline state={record.state} />

        {/* Info request needed */}
        {showInfoCard && info && (
          <div className="bg-accent-soft border-l-2 border-accent rounded-sm px-8 py-7 mb-10 fade-up">
            <div className="mono text-[11px] uppercase tracking-[0.1em] text-accent-ink mb-3">
              A little more needed
            </div>
            <div className="font-display text-[17px] leading-relaxed text-accent-ink max-w-[620px] mb-5">
              To get your fundraiser live, we'd love to confirm a few things:
            </div>
            <ul className="flex flex-col gap-2.5 mb-6">
              {info.items.map((item, i) => (
                <li
                  key={i}
                  className="flex items-start gap-3 text-[14px] text-accent-ink"
                >
                  <span className="mono text-accent-ink mt-0.5">◦</span>
                  <span>{item.description}</span>
                </li>
              ))}
            </ul>
            <Link
              href={`/organizer/info-request/${info.request_id}?campaign=${record.campaign_id}`}
              className="no-underline"
            >
              <Button variant="accent" className="px-5 py-2.5">
                Send what's needed →
              </Button>
            </Link>
          </div>
        )}

        {/* Zakat badge */}
        {record.public_zakat_badge_eligible && (
          <div className="bg-surface border border-hairline rounded-sm px-8 py-7 mb-10 fade-up">
            <div className="mono text-[11px] uppercase tracking-[0.1em] text-ink-3 mb-3 flex items-center gap-3 after:content-[''] after:flex-1 after:h-px after:bg-hairline">
              Zakat-verified
            </div>
            <p className="font-display text-[16px] text-ink leading-relaxed mb-4 max-w-[620px]">
              Donors will see that this fundraiser has been reviewed for zakat
              eligibility. They can give zakat toward:
            </p>
            <div className="flex flex-wrap gap-2">
              {record.public_donor_toggles.map((t) => (
                <span
                  key={t}
                  className="mono text-[11px] uppercase tracking-[0.08em] px-3 py-1.5 rounded-sm bg-accent-soft text-accent-ink"
                >
                  {TOGGLE_LABEL[t]}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Documents you've shared (only when docs were requested) */}
        {info && info.items.some((i) => i.accepts_formats.length > 0) && (
          <div className="mb-10 fade-up">
            <div className="mono text-[11px] uppercase tracking-[0.1em] text-ink-3 mb-4 flex items-center gap-3 after:content-[''] after:flex-1 after:h-px after:bg-hairline">
              Documents you've shared
            </div>
            <div className="bg-surface border border-hairline rounded-sm px-8 py-7">
              <p className="font-display italic text-[15px] text-ink-2 leading-relaxed max-w-[600px]">
                Once you send the items above, they'll appear here. You can view
                or replace anything at any time.
              </p>
            </div>
          </div>
        )}

        {/* Public summary */}
        {record.public_summary && (
          <div className="mb-10 fade-up">
            <div className="mono text-[11px] uppercase tracking-[0.1em] text-ink-3 mb-4 flex items-center gap-3 after:content-[''] after:flex-1 after:h-px after:bg-hairline">
              How donors will see your fundraiser
            </div>
            <div className="bg-surface-warm border border-hairline rounded-sm px-8 py-7">
              <p className="font-display text-[16px] text-ink leading-relaxed max-w-[640px]">
                {record.public_summary}
              </p>
            </div>
          </div>
        )}

        {/* Support footer */}
        <div className="text-center py-10 border-t border-hairline mt-6 mb-16 fade-up">
          <p className="font-display italic text-[14px] text-ink-3">
            If something looks wrong or you'd like to talk to a person, we're
            here —{" "}
            <a
              href="mailto:support@amanahtazkiyah.com"
              className="text-ink border-b border-ink-3"
            >
              support@amanahtazkiyah.com
            </a>
          </p>
        </div>
      </div>
    </Shell>
  );
}

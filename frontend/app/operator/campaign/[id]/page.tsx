"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api";
import { Shell, PaneLabel } from "@/components/ui/Shell";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Timeline } from "@/components/Timeline";
import { RoutingCard } from "@/components/RoutingCard";
import {
  AssessmentCard,
  Confidence,
  CitationList,
} from "@/components/Assessments";
import { Prose } from "@/components/Prose";
import { TOGGLE_LABEL, humanize } from "@/lib/labels";
import { formatCurrency, formatScore, formatDateTime } from "@/lib/format";
import type {
  CampaignIntelligenceRecord,
  HalalAssessment,
  ZakatAssessment,
  TrustAssessment,
  ContentQuality,
  ClusterAnalysis,
  PendingInfoRequest,
  InfoResponse,
  ReceivedItem,
  FraudSignal,
  MadhhabBreakdown,
} from "@/lib/types";

type Tone = "neutral" | "accent" | "warn" | "danger" | "calm";

const noop = (label: string) => () =>
  window.alert(`${label} — demo placeholder. No action taken.`);

// ─── Halal ──────────────────────────────────────────────
function HalalCard({ halal }: { halal: HalalAssessment }) {
  const tone: Tone =
    halal.status === "clear"
      ? "accent"
      : halal.status === "questionable"
        ? "warn"
        : "danger";
  return (
    <AssessmentCard
      title="Halal screening"
      badge={<Badge tone={tone}>{humanize(halal.status)}</Badge>}
      confidence={halal.confidence}
      reasoning={halal.reasoning}
      citations={halal.citations}
    >
      {halal.requires_scholar_review && (
        <div className="mt-3">
          <Badge tone="calm">Scholar review suggested</Badge>
        </div>
      )}
    </AssessmentCard>
  );
}

// ─── Zakat ──────────────────────────────────────────────
function MadhhabGrid({ breakdown }: { breakdown: MadhhabBreakdown }) {
  const schools: { key: keyof MadhhabBreakdown; label: string }[] = [
    { key: "hanafi", label: "Hanafi" },
    { key: "maliki", label: "Maliki" },
    { key: "shafii", label: "Shafiʿi" },
    { key: "hanbali", label: "Hanbali" },
  ];
  return (
    <div className="mt-4">
      <div className="mono text-[10px] uppercase tracking-[0.1em] text-ink-3 mb-2">
        Madhhab breakdown
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
        {schools.map((s) => (
          <div
            key={s.key}
            className="border border-hairline rounded-sm bg-surface-warm px-3 py-2.5"
          >
            <div className="mono text-[10px] uppercase tracking-[0.05em] text-ink-3">
              {s.label}
            </div>
            <div className="text-[13px] text-ink mt-0.5">
              {humanize(breakdown[s.key] as string)}
            </div>
          </div>
        ))}
      </div>
      {breakdown.notes && (
        <p className="font-display italic text-[12px] text-ink-3 mt-2 leading-snug">
          {breakdown.notes}
        </p>
      )}
    </div>
  );
}

function ZakatCard({ zakat }: { zakat: ZakatAssessment }) {
  return (
    <AssessmentCard
      title="Zakat assessment"
      badge={
        <Badge tone={zakat.zakat_verifiable ? "accent" : "warn"}>
          {zakat.zakat_verifiable ? "Zakat verifiable" : "Not zakat-verifiable"}
        </Badge>
      }
      confidence={zakat.confidence}
      reasoning={zakat.reasoning}
      citations={zakat.citations}
    >
      {zakat.quranic_category && (
        <div className="mt-3 text-[13px] text-ink-2">
          <span className="mono text-[10px] uppercase tracking-[0.08em] text-ink-3 mr-2">
            Category
          </span>
          {humanize(zakat.quranic_category)}
        </div>
      )}
      {zakat.applicable_donor_toggles.length > 0 && (
        <div className="mt-3">
          <div className="mono text-[10px] uppercase tracking-[0.1em] text-ink-3 mb-2">
            Applicable donor toggles
          </div>
          <div className="flex flex-wrap gap-2">
            {zakat.applicable_donor_toggles.map((t) => (
              <Badge key={t} tone="accent">
                {TOGGLE_LABEL[t]}
              </Badge>
            ))}
          </div>
        </div>
      )}
      {zakat.exclusion_reasons.length > 0 && (
        <div className="mt-3">
          <div className="mono text-[10px] uppercase tracking-[0.1em] text-ink-3 mb-2">
            Exclusions
          </div>
          <ul className="list-disc pl-5 text-[13px] text-ink-2 space-y-1">
            {zakat.exclusion_reasons.map((r, i) => (
              <li key={i}>{humanize(r)}</li>
            ))}
          </ul>
        </div>
      )}
      {zakat.madhhab_breakdown && (
        <MadhhabGrid breakdown={zakat.madhhab_breakdown} />
      )}
      <div className="mt-3 flex flex-wrap gap-2">
        {zakat.sadaqah_eligible && <Badge tone="calm">Sadaqah eligible</Badge>}
        {zakat.sadaqah_jariyah_eligible && (
          <Badge tone="calm">Sadaqah jariyah eligible</Badge>
        )}
      </div>
    </AssessmentCard>
  );
}

// ─── Trust ──────────────────────────────────────────────
function FraudSignalRow({ signal }: { signal: FraudSignal }) {
  const tone: Tone =
    signal.severity === "high"
      ? "danger"
      : signal.severity === "medium"
        ? "warn"
        : "neutral";
  return (
    <div className="border border-hairline rounded-sm bg-surface-warm px-4 py-3">
      <div className="flex items-center gap-3 mb-1">
        <Badge tone={tone}>{signal.severity}</Badge>
        <span className="text-[14px] font-medium">
          {humanize(signal.signal_type)}
        </span>
      </div>
      <p className="text-[13px] text-ink-2 leading-snug">{signal.evidence}</p>
    </div>
  );
}

function TrustCard({ trust }: { trust: TrustAssessment }) {
  const bvTone: Tone =
    trust.beneficiary_verification === "verified"
      ? "accent"
      : trust.beneficiary_verification === "partial"
        ? "warn"
        : "danger";
  return (
    <AssessmentCard
      title="Trust & safety"
      badge={<Badge tone={bvTone}>{humanize(trust.beneficiary_verification)} beneficiary</Badge>}
      confidence={trust.confidence}
      reasoning={trust.organizer_history_summary}
    >
      <div className="mt-3 flex items-center gap-3">
        <span className="mono text-[10px] uppercase tracking-[0.08em] text-ink-3">
          Organizer trust score
        </span>
        <Confidence value={trust.organizer_trust_score} />
        <span className="mono text-[12px] text-ink-2">
          {formatScore(trust.organizer_trust_score)}
        </span>
      </div>

      {trust.beneficiary_evidence && (
        <p className="font-display italic text-[12px] text-ink-3 mt-2 leading-snug">
          {trust.beneficiary_evidence}
        </p>
      )}

      <div className="mt-3 flex flex-wrap items-center gap-2">
        {trust.sanctions_screening_required ? (
          <Badge
            tone={
              trust.sanctions_screening_result === "clear"
                ? "accent"
                : trust.sanctions_screening_result === "flagged"
                  ? "warn"
                  : trust.sanctions_screening_result === "blocked"
                    ? "danger"
                    : "neutral"
            }
          >
            Sanctions ·{" "}
            {trust.sanctions_screening_result
              ? humanize(trust.sanctions_screening_result)
              : "pending"}
          </Badge>
        ) : (
          <Badge tone="neutral">Sanctions screening not required</Badge>
        )}
      </div>

      {trust.fraud_signals.length > 0 && (
        <div className="mt-4">
          <div className="mono text-[10px] uppercase tracking-[0.1em] text-ink-3 mb-2">
            Fraud signals
          </div>
          <div className="flex flex-col gap-2">
            {trust.fraud_signals.map((s, i) => (
              <FraudSignalRow key={i} signal={s} />
            ))}
          </div>
        </div>
      )}
    </AssessmentCard>
  );
}

// ─── Content quality ────────────────────────────────────
function QualityCard({ quality }: { quality: ContentQuality }) {
  return (
    <AssessmentCard
      title="Content quality"
      confidence={quality.confidence}
      badge={
        <Badge tone="calm">
          Completeness {Math.round(quality.completeness_score * 100)}%
        </Badge>
      }
    >
      {quality.has_mixed_eligibility &&
        quality.mixed_eligibility_template_suggested && (
          <div className="mt-3 border-l-2 border-accent bg-accent-soft rounded-sm px-4 py-3">
            <div className="mono text-[10px] uppercase tracking-[0.1em] text-accent mb-2">
              Mixed eligibility · template wording suggested
            </div>
            <p className="font-display text-[14px] text-accent-ink leading-relaxed whitespace-pre-line">
              {quality.mixed_eligibility_template_suggested}
            </p>
          </div>
        )}

      {quality.missing_fields.length > 0 && (
        <div className="mt-3">
          <div className="mono text-[10px] uppercase tracking-[0.1em] text-ink-3 mb-2">
            Missing fields
          </div>
          <div className="flex flex-wrap gap-2">
            {quality.missing_fields.map((f, i) => (
              <Badge key={i} tone="warn">
                {humanize(f)}
              </Badge>
            ))}
          </div>
        </div>
      )}

      {quality.vague_areas.length > 0 && (
        <div className="mt-3">
          <div className="mono text-[10px] uppercase tracking-[0.1em] text-ink-3 mb-2">
            Vague areas
          </div>
          <ul className="list-disc pl-5 text-[13px] text-ink-2 space-y-1">
            {quality.vague_areas.map((a, i) => (
              <li key={i}>{humanize(a)}</li>
            ))}
          </ul>
        </div>
      )}

      {quality.suggested_improvements.length > 0 && (
        <div className="mt-3">
          <div className="mono text-[10px] uppercase tracking-[0.1em] text-ink-3 mb-2">
            Suggested improvements
          </div>
          <ul className="list-disc pl-5 text-[13px] text-ink-2 space-y-1">
            {quality.suggested_improvements.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
        </div>
      )}
    </AssessmentCard>
  );
}

// ─── Cluster ────────────────────────────────────────────
function ClusterCard({ cluster }: { cluster: ClusterAnalysis }) {
  if (!cluster.cluster_id) {
    return (
      <AssessmentCard title="Cluster analysis">
        <p className="text-[14px] text-ink-3">No cluster — routine campaign.</p>
      </AssessmentCard>
    );
  }
  return (
    <AssessmentCard
      title="Cluster analysis"
      badge={
        <Link
          href={`/operator/cluster/${cluster.cluster_id}`}
          className="no-underline"
        >
          <Badge tone="calm">View cluster →</Badge>
        </Link>
      }
    >
      {cluster.cluster_theme && (
        <p className="text-[14px] text-ink-2">{cluster.cluster_theme}</p>
      )}
      {cluster.consolidation_recommendation && (
        <p className="font-display italic text-[13px] text-ink-3 mt-2 leading-snug">
          {cluster.consolidation_recommendation}
        </p>
      )}
      {cluster.similar_campaigns.length > 0 && (
        <div className="mt-3 flex flex-col gap-2">
          {cluster.similar_campaigns.map((s) => (
            <Link
              key={s.campaign_id}
              href={`/operator/campaign/${s.campaign_id}`}
              className="no-underline text-ink"
            >
              <div className="border border-hairline rounded-sm bg-surface-warm px-4 py-3 hover:border-hairline-strong transition-colors flex items-center justify-between gap-4">
                <div>
                  <span className="mono text-[12px] text-ink-3 mr-2">
                    {s.campaign_id}
                  </span>
                  <span className="text-[13px] text-ink-2">
                    {s.similarity_reasoning}
                  </span>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  <Badge tone="neutral">
                    {Math.round(s.similarity_score * 100)}% similar
                  </Badge>
                  <Badge tone="calm">{humanize(s.suggested_action)}</Badge>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </AssessmentCard>
  );
}

// ─── Pending info request ───────────────────────────────
function PendingInfoRequestSection({ req }: { req: PendingInfoRequest }) {
  return (
    <section className="mb-10">
      <PaneLabel>
        {req.is_followup ? "Follow-up drafted" : "Drafted info request"}
      </PaneLabel>
      <div className="bg-surface border border-hairline rounded-sm p-6 fade-up">
        <div className="flex items-center justify-between gap-4 mb-4 flex-wrap">
          <span className="mono text-[12px] text-ink-3">{req.request_id}</span>
          <Badge tone={req.auto_send_eligible ? "accent" : "calm"}>
            {req.auto_send_eligible
              ? req.auto_sent_at
                ? "Auto-sent"
                : "Auto-send eligible"
              : "Operator approval required"}
          </Badge>
        </div>

        <div className="bg-bg-2 rounded-sm px-5 py-4 mb-4">
          <div className="mono text-[10px] uppercase tracking-[0.1em] text-ink-3 mb-2">
            Draft message · editable
          </div>
          <Prose
            text={req.draft_message}
            className="font-display text-[14px] text-ink leading-relaxed"
          />
        </div>

        <div className="flex flex-col gap-2 mb-4">
          {req.items.map((item, i) => (
            <div
              key={i}
              className="border border-hairline rounded-sm bg-surface-warm px-4 py-3"
            >
              <div className="flex items-center gap-3 mb-1">
                <span className="mono text-[10px] text-ink-3">
                  {String(i + 1).padStart(2, "0")}
                </span>
                <span className="text-[14px] font-medium">
                  {humanize(item.item_type)}
                </span>
                <Badge tone={item.required ? "warn" : "neutral"}>
                  {item.required ? "Required" : "Optional"}
                </Badge>
              </div>
              <p className="text-[13px] text-ink-2 leading-snug">
                {item.description}
              </p>
              {item.why_needed && (
                <p className="font-display italic text-[12px] text-ink-3 mt-1 leading-snug">
                  {item.why_needed}
                </p>
              )}
            </div>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-x-6 gap-y-2 mb-5 mono text-[11px] text-ink-3">
          {req.triggered_by_rules.length > 0 && (
            <span>
              Triggered by:{" "}
              {req.triggered_by_rules.map((r) => humanize(r)).join(" · ")}
            </span>
          )}
          <span>
            ~{req.estimated_review_time_saved_hours}h review time saved
          </span>
        </div>

        <div className="flex flex-wrap gap-3">
          <Button variant="primary" onClick={noop("Approve & send")}>
            Approve &amp; send
          </Button>
          <Button onClick={noop("Edit")}>Edit</Button>
          <Button onClick={noop("Reassign")}>Reassign</Button>
        </div>
      </div>
    </section>
  );
}

// ─── Info response history ──────────────────────────────
function ValidationRow({ item }: { item: ReceivedItem }) {
  const borderTone: Record<ReceivedItem["validation_status"], string> = {
    satisfies: "border-l-accent",
    partial: "border-l-warn",
    insufficient: "border-l-danger",
    wrong_type: "border-l-danger",
  };
  const tagTone: Record<ReceivedItem["validation_status"], Tone> = {
    satisfies: "accent",
    partial: "warn",
    insufficient: "danger",
    wrong_type: "danger",
  };
  const updates = Object.entries(item.record_field_updates ?? {});
  return (
    <div
      className={`border border-hairline border-l-2 ${borderTone[item.validation_status]} rounded-sm bg-surface-warm px-5 py-4`}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="font-display text-[16px] tracking-[-0.01em]">
          {humanize(item.item_type)}
        </div>
        <Badge tone={tagTone[item.validation_status]}>
          {humanize(item.validation_status)}
        </Badge>
      </div>
      {item.content_summary && (
        <p className="text-[13px] text-ink-2 leading-relaxed mt-2">
          {item.content_summary}
        </p>
      )}
      {item.validation_reasoning && (
        <p className="font-display italic text-[12px] text-ink-3 mt-2 leading-snug">
          {item.validation_reasoning}
        </p>
      )}
      {updates.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-2">
          {updates.map(([k, v]) => (
            <span
              key={k}
              className="mono text-[10px] bg-bg-2 text-ink-2 rounded-sm px-2 py-1"
            >
              <span className="text-accent-ink">{humanize(k)}</span> →{" "}
              {typeof v === "object" ? JSON.stringify(v) : String(v)}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

function ResponseSection({ response }: { response: InfoResponse }) {
  const counts = response.items_received.reduce(
    (acc, it) => {
      acc[it.validation_status] = (acc[it.validation_status] ?? 0) + 1;
      return acc;
    },
    {} as Record<string, number>,
  );
  const satisfied = counts.satisfies ?? 0;
  const total = response.items_received.length;
  const clearedSignals = response.items_received.some(
    (it) => it.validation_status === "satisfies",
  );

  return (
    <section className="mb-10">
      <PaneLabel>Organizer response · validated by engine</PaneLabel>
      <div className="bg-surface border border-hairline rounded-sm p-6 fade-up">
        <div className="flex items-baseline justify-between gap-4 mb-5 flex-wrap">
          <div className="font-display text-[22px] font-light tracking-[-0.02em]">
            Engine validated {satisfied} of {total}{" "}
            {total === 1 ? "item" : "items"}
          </div>
          <span className="mono text-[11px] text-ink-3">
            {response.request_id} · {formatDateTime(response.submitted_at)}
          </span>
        </div>

        {clearedSignals && (
          <div className="flex items-center gap-5 bg-accent-soft border-l-2 border-accent rounded-sm px-6 py-4 mb-6">
            <div className="mono text-[11px] uppercase tracking-[0.08em] text-accent-ink">
              Response status
            </div>
            <div className="font-display italic text-[14px] text-accent-ink flex-1">
              {humanize(response.overall_status)} — validated items updated the
              record. See field updates per item below.
            </div>
          </div>
        )}

        <div className="flex flex-col gap-3.5 mb-6">
          {response.items_received.map((item, i) => (
            <ValidationRow key={i} item={item} />
          ))}
        </div>

        {response.organizer_message && (
          <div className="bg-bg-2 rounded-sm px-6 py-4">
            <div className="mono text-[10px] uppercase tracking-[0.1em] text-ink-3 mb-2">
              Organizer note
            </div>
            <p className="font-display italic text-[14px] text-ink leading-relaxed">
              {response.organizer_message}
            </p>
          </div>
        )}

        {response.follow_up_request && (
          <div className="mt-6">
            <PendingInfoRequestSection req={response.follow_up_request} />
          </div>
        )}
      </div>
    </section>
  );
}

// ─── Page ───────────────────────────────────────────────
export default function CampaignDetailPage({
  params,
}: {
  params: { id: string };
}) {
  const { id } = params;
  const { data, isLoading, error } = useQuery({
    queryKey: ["campaign", id],
    queryFn: () => api.campaign(id),
  });

  const crumbs = (
    <span>
      <Link href="/operator/queue" className="text-ink-3 no-underline hover:text-ink">
        Queue
      </Link>
      <span className="mx-2 text-ink-4">/</span>
      <span>{id}</span>
    </span>
  );

  if (isLoading) {
    return (
      <Shell crumbs={crumbs}>
        <p className="text-ink-3">Loading campaign…</p>
      </Shell>
    );
  }

  if (error || !data) {
    return (
      <Shell crumbs={crumbs}>
        <p className="text-[color:var(--danger)]">
          Could not load {id}. Is the backend running on :8000?
        </p>
      </Shell>
    );
  }

  const record: CampaignIntelligenceRecord = data;
  const ix = record.intake_snapshot;

  return (
    <Shell crumbs={crumbs}>
      {/* Campaign header */}
      <div className="mb-6 fade-up">
        <div className="mono text-[12px] uppercase tracking-[0.05em] text-ink-3 mb-2">
          {record.campaign_id} · {humanize(ix.fundraiser_type)}
        </div>
        <h1 className="font-display text-[38px] font-light tracking-[-0.025em] leading-tight mb-4 max-w-[720px]">
          {ix.title}
        </h1>
        <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-[13px] text-ink-2">
          <span>
            <span className="text-ink-3 mr-1.5">Goal</span>
            <span className="mono text-[12px]">
              {formatCurrency(ix.goal_amount, ix.currency)}
            </span>
          </span>
          <span>
            <span className="text-ink-3 mr-1.5">Impact</span>
            <span className="mono text-[12px]">{ix.location_of_impact}</span>
          </span>
          <span>
            <span className="text-ink-3 mr-1.5">Category</span>
            <span className="mono text-[12px]">{humanize(ix.category)}</span>
          </span>
          <span>
            <span className="text-ink-3 mr-1.5">Submitted</span>
            <span className="mono text-[12px]">
              {formatDateTime(ix.submitted_at)}
            </span>
          </span>
        </div>
      </div>

      <Timeline state={record.state} />

      <RoutingCard routing={record.routing} />

      {/* Phase 1 assessments */}
      <section className="mb-10">
        <PaneLabel>Engine assessments</PaneLabel>
        <HalalCard halal={record.halal} />
        <ZakatCard zakat={record.zakat} />
        <TrustCard trust={record.trust} />
        <QualityCard quality={record.quality} />
        <ClusterCard cluster={record.cluster} />
      </section>

      {record.pending_info_request && (
        <PendingInfoRequestSection req={record.pending_info_request} />
      )}

      {record.info_response_history.map((resp, i) => (
        <ResponseSection key={i} response={resp} />
      ))}

      {/* Action bar */}
      <div className="flex flex-wrap items-center justify-between gap-4 py-6 border-t border-hairline mb-12 fade-up">
        <p className="font-display italic text-[12px] text-ink-3 max-w-[420px] leading-snug">
          Engine handled the mechanical work. Your judgment is needed only here,
          where it matters.
        </p>
        <div className="flex flex-wrap gap-3">
          <Button onClick={noop("Reassign lane")}>Reassign lane</Button>
          <Button onClick={noop("Reject campaign")}>Reject campaign</Button>
          <Button variant="primary" onClick={noop("Approve")}>
            Approve as drafted
          </Button>
        </div>
      </div>
    </Shell>
  );
}

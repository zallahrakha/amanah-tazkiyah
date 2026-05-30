"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api";
import { Shell, PaneLabel } from "@/components/ui/Shell";
import { Button } from "@/components/ui/Button";
import { QueueRow } from "@/components/QueueRow";
import type { CampaignIntelligenceRecord, RoutingAction } from "@/lib/types";

// Groups members into operator-facing sections by routing action.
const SECTIONS: { key: string; label: string; actions: RoutingAction[] }[] = [
  {
    key: "approved",
    label: "Auto-approved · verified partners",
    actions: ["auto_approved"],
  },
  {
    key: "info",
    label: "Info request sent",
    actions: ["auto_info_request_sent", "draft_info_request"],
  },
  {
    key: "review",
    label: "Awaiting review",
    actions: [
      "standard_review",
      "expedited_review",
      "high_risk_review",
      "senior_scholar_review",
      "zakat_team_review",
      "payments_compliance_review",
    ],
  },
  {
    key: "rejected",
    label: "Likely duplicates · recommend reject",
    actions: ["auto_rejected", "reject"],
  },
];

export default function ClusterPage({
  params,
}: {
  params: { id: string };
}) {
  const { id } = params;

  const queueQ = useQuery({ queryKey: ["queue"], queryFn: api.queue });
  const autoQ = useQuery({ queryKey: ["auto"], queryFn: api.autoDecisions });

  const isLoading = queueQ.isLoading || autoQ.isLoading;
  const error = queueQ.error || autoQ.error;

  // Merge both feeds, dedupe by campaign_id, filter to this cluster.
  const byId = new Map<string, CampaignIntelligenceRecord>();
  for (const r of [...(queueQ.data ?? []), ...(autoQ.data ?? [])]) {
    byId.set(r.campaign_id, r);
  }
  const members = [...byId.values()].filter(
    (r) => r.cluster.cluster_id === id,
  );
  const theme = members.find((m) => m.cluster.cluster_theme)?.cluster
    .cluster_theme;

  const grouped = SECTIONS.map((s) => ({
    ...s,
    items: members.filter((m) => s.actions.includes(m.routing.action)),
  })).filter((s) => s.items.length);

  // Anything not captured by the section map.
  const claimed = new Set(grouped.flatMap((g) => g.items.map((i) => i.campaign_id)));
  const other = members.filter((m) => !claimed.has(m.campaign_id));

  const partnerSuggestions = members.filter(
    (m) =>
      m.routing.action === "draft_info_request" ||
      m.routing.action === "auto_info_request_sent",
  ).length;

  const crumbs = (
    <span>
      <Link
        href="/operator/queue"
        className="text-ink-3 no-underline hover:text-ink"
      >
        Queue
      </Link>
      <span className="mx-2 text-ink-4">/</span>
      <span>Cluster · {id}</span>
    </span>
  );

  return (
    <Shell crumbs={crumbs}>
      <div className="mb-8 fade-up">
        <div className="mono text-[12px] uppercase tracking-[0.05em] text-ink-3 mb-2">
          Crisis cluster · {id}
        </div>
        <h1 className="font-display text-[34px] font-light tracking-[-0.025em] mb-2">
          {theme ?? "Related campaigns"}
        </h1>
        <p className="mono text-[12px] text-ink-3">
          {members.length} related {members.length === 1 ? "campaign" : "campaigns"}
        </p>
      </div>

      {isLoading && <p className="text-ink-3">Loading cluster…</p>}
      {error && (
        <p className="text-[color:var(--danger)]">
          Could not reach the engine API. Is the backend running on :8000?
        </p>
      )}
      {!isLoading && !error && !members.length && (
        <p className="text-ink-3">
          No campaigns found in cluster {id}.
        </p>
      )}

      {partnerSuggestions > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-4 bg-surface-warm border border-hairline rounded-sm px-6 py-4 mb-8 fade-up">
          <p className="font-display italic text-[14px] text-ink-2">
            {partnerSuggestions} campaigns share a verified-partner path. Review
            the suggestions together.
          </p>
          <Button
            variant="primary"
            onClick={() =>
              window.alert(
                `Send all ${partnerSuggestions} partner suggestions — demo placeholder. No action taken.`,
              )
            }
          >
            Send all {partnerSuggestions} partner suggestions
          </Button>
        </div>
      )}

      {grouped.map((g) => (
        <section key={g.key} className="mb-8">
          <PaneLabel>
            {g.label} · {g.items.length}
          </PaneLabel>
          <div className="flex flex-col gap-2.5">
            {g.items.map((r) => (
              <QueueRow key={r.campaign_id} record={r} />
            ))}
          </div>
        </section>
      ))}

      {other.length > 0 && (
        <section className="mb-8">
          <PaneLabel>Other · {other.length}</PaneLabel>
          <div className="flex flex-col gap-2.5">
            {other.map((r) => (
              <QueueRow key={r.campaign_id} record={r} />
            ))}
          </div>
        </section>
      )}
    </Shell>
  );
}

"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api";
import { Shell, PaneLabel } from "@/components/ui/Shell";
import { QueueRow } from "@/components/QueueRow";
import { StatusBanner } from "@/components/StatusBanner";
import type { CampaignIntelligenceRecord, Priority } from "@/lib/types";

const ORDER: Priority[] = ["urgent", "high", "medium", "low"];
const SECTION_LABEL: Record<Priority, string> = {
  urgent: "Urgent",
  high: "High priority",
  medium: "Standard",
  low: "Low priority",
};

function clusterOf(records: CampaignIntelligenceRecord[]) {
  const byCluster = new Map<string, CampaignIntelligenceRecord[]>();
  for (const r of records) {
    const id = r.cluster.cluster_id;
    if (id) {
      byCluster.set(id, [...(byCluster.get(id) || []), r]);
    }
  }
  // Return the largest cluster with 2+ members, if any.
  let best: { id: string; theme: string; members: CampaignIntelligenceRecord[] } | null = null;
  for (const [id, members] of byCluster) {
    if (members.length >= 2 && (!best || members.length > best.members.length)) {
      best = { id, theme: members[0].cluster.cluster_theme || id, members };
    }
  }
  return best;
}

export default function QueuePage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["queue"],
    queryFn: api.queue,
    refetchInterval: 15_000,
  });

  const records = data ?? [];
  const cluster = clusterOf(records);
  const grouped = ORDER.map((p) => ({
    priority: p,
    items: records.filter((r) => r.routing.priority === p),
  })).filter((g) => g.items.length);

  return (
    <Shell crumbs={<span>Operator · Queue</span>}>
      <div className="mb-8 fade-up">
        <h1 className="font-display text-[34px] font-light tracking-[-0.025em] mb-2">
          Review queue
        </h1>
        <p className="mono text-[12px] text-ink-3">
          {records.length} actionable {records.length === 1 ? "item" : "items"}
        </p>
      </div>

      {cluster && (
        <Link href={`/operator/cluster/${cluster.id}`} className="no-underline">
          <StatusBanner
            label="Crisis cluster"
            message={
              <>
                {cluster.theme} — {cluster.members.length} related campaigns. Review together →
              </>
            }
            meta={cluster.id}
          />
        </Link>
      )}

      {isLoading && <p className="text-ink-3">Loading queue…</p>}
      {error && (
        <p className="text-[color:var(--danger)]">
          Could not reach the engine API. Is the backend running on :8000?
        </p>
      )}
      {!isLoading && !records.length && (
        <p className="text-ink-3">
          Queue is empty. Process campaigns via the engine to populate it.
        </p>
      )}

      {grouped.map((g) => (
        <section key={g.priority} className="mb-8">
          <PaneLabel>{SECTION_LABEL[g.priority]}</PaneLabel>
          <div className="flex flex-col gap-2.5">
            {g.items.map((r) => (
              <QueueRow key={r.campaign_id} record={r} />
            ))}
          </div>
        </section>
      ))}
    </Shell>
  );
}

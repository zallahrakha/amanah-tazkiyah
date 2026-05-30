"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { api } from "@/lib/api";
import { Shell, PaneLabel } from "@/components/ui/Shell";
import { Badge } from "@/components/ui/Badge";
import { ACTION_LABEL } from "@/lib/labels";
import { formatDateTime } from "@/lib/format";
import type { RoutingAction } from "@/lib/types";

const ACTION_TONE: Partial<Record<RoutingAction, "accent" | "warn" | "danger" | "calm">> = {
  auto_approved: "accent",
  auto_rejected: "danger",
  auto_info_request_sent: "calm",
};

export default function AutoDecisionsPage() {
  const { data, isLoading, error } = useQuery({
    queryKey: ["auto"],
    queryFn: api.autoDecisions,
  });

  const records = data ?? [];

  const crumbs = (
    <span>
      <Link
        href="/operator/queue"
        className="text-ink-3 no-underline hover:text-ink"
      >
        Queue
      </Link>
      <span className="mx-2 text-ink-4">/</span>
      <span>Auto-decision audit</span>
    </span>
  );

  return (
    <Shell crumbs={crumbs}>
      <div className="mb-8 fade-up">
        <h1 className="font-display text-[34px] font-light tracking-[-0.025em] mb-2">
          Auto-decision audit
        </h1>
        <p className="mono text-[12px] text-ink-3">
          {records.length} auto-executed{" "}
          {records.length === 1 ? "action" : "actions"} on the ledger · sampled
          for spot-check
        </p>
      </div>

      {isLoading && <p className="text-ink-3">Loading audit feed…</p>}
      {error && (
        <p className="text-[color:var(--danger)]">
          Could not reach the engine API. Is the backend running on :8000?
        </p>
      )}
      {!isLoading && !error && !records.length && (
        <p className="text-ink-3">
          No auto-executed decisions yet. The engine acts only on the clear
          cases.
        </p>
      )}

      {records.length > 0 && (
        <section>
          <PaneLabel>Ledger</PaneLabel>
          <div className="flex flex-col gap-2">
            {records.map((r) => (
              <Link
                key={r.campaign_id}
                href={`/operator/campaign/${r.campaign_id}`}
                className="block no-underline text-ink group"
              >
                <div className="bg-surface border border-hairline rounded-sm px-5 py-4 hover:border-hairline-strong transition-colors">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <div className="flex items-center gap-3">
                        <span className="mono text-[12px] text-ink-3">
                          {r.campaign_id}
                        </span>
                        <span className="font-display text-[16px] tracking-[-0.015em] group-hover:text-accent transition-colors">
                          {r.intake_snapshot.title}
                        </span>
                      </div>
                      {r.routing.auto_execution_reasoning && (
                        <p className="font-display italic text-[13px] text-ink-3 mt-1.5 leading-snug max-w-[680px]">
                          {r.routing.auto_execution_reasoning}
                        </p>
                      )}
                    </div>
                    <div className="flex flex-col items-end gap-2 flex-shrink-0">
                      <Badge tone={ACTION_TONE[r.routing.action] ?? "neutral"}>
                        {ACTION_LABEL[r.routing.action]}
                      </Badge>
                      <span className="mono text-[11px] text-ink-3">
                        {formatDateTime(
                          r.routing.auto_executed_at ?? r.generated_at,
                        )}
                      </span>
                    </div>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </section>
      )}
    </Shell>
  );
}

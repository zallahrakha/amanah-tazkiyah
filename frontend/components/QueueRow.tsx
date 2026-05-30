import Link from "next/link";
import type { CampaignIntelligenceRecord } from "@/lib/types";
import { ACTION_LABEL, STATE_LABEL, TEAM_LABEL } from "@/lib/labels";
import { formatCurrency, formatScore, relativeFromNow } from "@/lib/format";
import { Badge } from "./ui/Badge";

const PRIORITY_TONE = {
  urgent: "danger",
  high: "warn",
  medium: "calm",
  low: "neutral",
} as const;

export function QueueRow({ record }: { record: CampaignIntelligenceRecord }) {
  const { intake_snapshot: ix, routing, trust } = record;
  return (
    <Link
      href={`/operator/campaign/${record.campaign_id}`}
      className="block no-underline text-ink group"
    >
      <div className="bg-surface border border-hairline rounded-sm px-5 py-4 grid grid-cols-[auto_1fr_auto] gap-4 items-center transition-colors hover:border-hairline-strong">
        <div className="mono text-[12px] text-ink-3 w-14">{record.campaign_id}</div>
        <div>
          <div className="font-display text-[17px] tracking-[-0.015em] group-hover:text-accent transition-colors">
            {ix.title}
          </div>
          <div className="mono text-[11px] text-ink-3 mt-1">
            {STATE_LABEL[record.state]} · {TEAM_LABEL[routing.assigned_team]} ·{" "}
            {formatCurrency(ix.goal_amount, ix.currency)} ·{" "}
            trust {formatScore(trust.organizer_trust_score)} ·{" "}
            {relativeFromNow(record.state_updated_at)}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Badge tone={PRIORITY_TONE[routing.priority]}>{routing.priority}</Badge>
          <Badge tone="neutral">{ACTION_LABEL[routing.action]}</Badge>
        </div>
      </div>
    </Link>
  );
}

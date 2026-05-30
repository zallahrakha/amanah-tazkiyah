import clsx from "clsx";
import type { CampaignState } from "@/lib/types";

type StepState = "done" | "current" | "pending";

interface Step {
  key: string;
  label: string;
  desc: string;
}

// The lifecycle phases both surfaces share. The current campaign state maps
// to one phase; everything before it is done, everything after pending.
const PHASES: Step[] = [
  { key: "submitted", label: "Submitted", desc: "Campaign received" },
  { key: "analysis", label: "Engine analysis", desc: "Nine modules assessed in parallel" },
  { key: "info", label: "Info request", desc: "Clarification requested / received" },
  { key: "review", label: "Operator review", desc: "Human decision" },
  { key: "decision", label: "Decision", desc: "Live or resolved" },
];

const STATE_PHASE: Record<CampaignState, number> = {
  submitted: 0,
  engine_analyzing: 1,
  auto_approved: 4,
  auto_rejected: 4,
  awaiting_organizer_info_auto_sent: 2,
  awaiting_operator_draft_review: 2,
  awaiting_organizer_info_human_sent: 2,
  response_received_validating: 2,
  awaiting_operator_decision: 3,
  awaiting_operator_review: 3,
  awaiting_payments_compliance: 3,
  awaiting_zakat_team: 3,
  awaiting_senior_scholar: 3,
  approved: 4,
  rejected: 4,
};

export function Timeline({ state }: { state: CampaignState }) {
  const active = STATE_PHASE[state];
  return (
    <div className="bg-surface-warm border border-hairline rounded-sm px-6 py-5 mb-8 fade-up">
      <div className="mono text-[11px] uppercase tracking-[0.1em] text-ink-3 mb-4">
        Lifecycle
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-5 gap-y-4">
        {PHASES.map((p, i) => {
          const s: StepState = i < active ? "done" : i === active ? "current" : "pending";
          return (
            <div
              key={p.key}
              className={clsx(
                "px-3 first:pl-0 border-l border-hairline first:border-l-0 relative",
              )}
            >
              <div
                className={clsx(
                  "mono text-[11px] uppercase tracking-[0.05em] mb-1",
                  s === "done" && "text-accent",
                  s === "current" && "text-accent font-semibold",
                  s === "pending" && "text-ink-4",
                )}
              >
                {p.label}
              </div>
              <div
                className={clsx(
                  "text-[13px] leading-snug font-display",
                  s === "pending" ? "text-ink-4 italic" : "text-ink",
                  s === "current" && "not-italic",
                )}
              >
                {p.desc}
              </div>
              {s === "current" && (
                <span className="absolute -bottom-1 left-3 first:left-0 w-2 h-2 rounded-full bg-accent ring-4 ring-accent-soft" />
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}

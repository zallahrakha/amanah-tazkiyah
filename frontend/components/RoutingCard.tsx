import type { RoutingRecommendation } from "@/lib/types";
import { ACTION_LABEL, PRIORITY_LABEL, TEAM_LABEL } from "@/lib/labels";

// Dark routing recommendation panel — the engine's handoff to the operator.
export function RoutingCard({ routing }: { routing: RoutingRecommendation }) {
  return (
    <div className="bg-ink text-bg rounded-sm p-6 mb-8 fade-up">
      <div className="mono text-[11px] uppercase tracking-[0.1em] text-ink-4 mb-3">
        Engine recommendation
      </div>
      <div className="flex items-baseline gap-4 flex-wrap">
        <span className="font-display text-[24px] font-light tracking-[-0.02em]">
          {ACTION_LABEL[routing.action]}
        </span>
        <span className="mono text-[11px] text-ink-4">
          {TEAM_LABEL[routing.assigned_team]} · {PRIORITY_LABEL[routing.priority]} priority
          {" · "}~{routing.estimated_human_review_minutes} min
        </span>
      </div>
      <p className="font-display italic text-[14px] text-bg/85 mt-3 leading-relaxed max-w-[680px]">
        {routing.reasoning}
      </p>
      {routing.auto_executable && (
        <div className="mt-4 pt-4 border-t border-white/10">
          <span className="mono text-[10px] uppercase tracking-[0.1em] text-accent">
            Auto-executed
          </span>
          <p className="text-[13px] text-bg/70 mt-1.5 leading-snug">
            {routing.auto_execution_reasoning}
          </p>
        </div>
      )}
    </div>
  );
}

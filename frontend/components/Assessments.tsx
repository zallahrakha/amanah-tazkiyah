import type { Citation } from "@/lib/types";
import { formatPercent } from "@/lib/format";
import { Badge } from "./ui/Badge";
import { Prose } from "./Prose";
import type { ReactNode } from "react";

export function Confidence({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const tone =
    value >= 0.9 ? "var(--accent)" : value >= 0.75 ? "var(--warn)" : "var(--danger)";
  return (
    <div className="flex items-center gap-2">
      <div className="w-20 h-1 rounded-sm bg-bg-2 overflow-hidden">
        <div className="h-full rounded-sm" style={{ width: `${pct}%`, background: tone }} />
      </div>
      <span className="mono text-[11px] text-ink-3">{formatPercent(value)}</span>
    </div>
  );
}

export function CitationList({ citations }: { citations: Citation[] }) {
  if (!citations.length) return null;
  return (
    <div className="mt-3 flex flex-col gap-2">
      {citations.map((c, i) => (
        <div
          key={i}
          className="border-l-2 border-accent bg-accent-soft rounded-sm px-3 py-2"
        >
          <div className="mono text-[10px] uppercase tracking-[0.08em] text-accent mb-1">
            {c.source_title}
            {c.section ? ` · ${c.section}` : ""}
          </div>
          <div className="font-display italic text-[13px] text-accent-ink leading-snug">
            “{c.quote}”
          </div>
          <div className="text-[12px] text-ink-2 mt-1.5 leading-snug">
            {c.relevance_note}
          </div>
        </div>
      ))}
    </div>
  );
}

export function AssessmentCard({
  title,
  badge,
  confidence,
  reasoning,
  citations,
  children,
}: {
  title: string;
  badge?: ReactNode;
  confidence?: number;
  reasoning?: string;
  citations?: Citation[];
  children?: ReactNode;
}) {
  return (
    <div className="bg-surface border border-hairline rounded-sm p-6 mb-4 fade-up">
      <div className="flex items-start justify-between gap-4 mb-3">
        <h3 className="font-display text-[20px] font-normal tracking-[-0.02em]">
          {title}
        </h3>
        <div className="flex items-center gap-3">
          {confidence !== undefined && <Confidence value={confidence} />}
          {badge}
        </div>
      </div>
      {reasoning && (
        <Prose
          text={reasoning}
          className="text-[14px] text-ink-2 leading-relaxed"
        />
      )}
      {children}
      {citations && <CitationList citations={citations} />}
    </div>
  );
}

export { Badge };

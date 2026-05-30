import type { ReactNode } from "react";
import { Pulse } from "./ui/Badge";

// Dark alert/handoff banner with a pulsing dot (mockup: .alert-bar).
export function StatusBanner({
  label,
  message,
  meta,
}: {
  label: string;
  message: ReactNode;
  meta?: ReactNode;
}) {
  return (
    <div className="bg-ink text-bg rounded-sm px-6 py-4 mb-8 flex items-center gap-5 fade-up">
      <Pulse />
      <span className="mono text-[11px] uppercase tracking-[0.1em] text-ink-4">
        {label}
      </span>
      <span className="font-display italic text-[16px] text-bg">{message}</span>
      {meta && <span className="ml-auto mono text-[11px] text-ink-4">{meta}</span>}
    </div>
  );
}

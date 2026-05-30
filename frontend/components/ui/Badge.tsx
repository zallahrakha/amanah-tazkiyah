import clsx from "clsx";
import type { ReactNode } from "react";

type Tone = "neutral" | "accent" | "warn" | "danger" | "calm";

const TONE: Record<Tone, string> = {
  neutral: "bg-bg-2 text-ink-2",
  accent: "bg-accent-soft text-accent-ink",
  warn: "bg-warn-soft text-warn-ink",
  danger: "bg-danger-soft text-[color:var(--danger)]",
  calm: "bg-calm-soft text-calm",
};

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: ReactNode;
  tone?: Tone;
  className?: string;
}) {
  return (
    <span
      className={clsx(
        "mono inline-block text-[10px] uppercase tracking-[0.08em] px-2.5 py-1 rounded-sm whitespace-nowrap",
        TONE[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

// Pulsing dot used in alert banners.
export function Pulse() {
  return (
    <span
      className="w-2 h-2 rounded-full bg-accent flex-shrink-0"
      style={{ animation: "pulse 2s infinite" }}
    />
  );
}

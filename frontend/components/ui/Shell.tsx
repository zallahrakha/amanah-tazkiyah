import Link from "next/link";
import type { ReactNode } from "react";

export function Shell({
  children,
  crumbs,
  opId = "operator · demo",
}: {
  children: ReactNode;
  crumbs?: ReactNode;
  opId?: string;
}) {
  return (
    <div className="shell">
      <div className="flex items-center justify-between py-5 border-b border-hairline mb-8">
        <Link href="/" className="wordmark no-underline text-ink">
          Amanah <em>Tazkiyah</em>
        </Link>
        {crumbs && <div className="text-[13px] text-ink-3">{crumbs}</div>}
        <div className="mono text-[12px] text-ink-3">{opId}</div>
      </div>
      {children}
    </div>
  );
}

export function PaneLabel({ children }: { children: ReactNode }) {
  return (
    <div className="mono text-[11px] uppercase tracking-[0.1em] text-ink-3 mb-4 flex items-center gap-3 after:content-[''] after:flex-1 after:h-px after:bg-hairline">
      {children}
    </div>
  );
}

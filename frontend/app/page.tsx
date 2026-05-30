import Link from "next/link";
import { Shell } from "@/components/ui/Shell";

export default function Home() {
  return (
    <Shell opId="demo">
      <div className="max-w-[760px] fade-up">
        <div className="mono text-[12px] uppercase tracking-[0.1em] text-ink-3 mb-4">
          Campaign-intelligence engine · LaunchGood
        </div>
        <h1 className="font-display text-[44px] leading-[1.05] font-light tracking-[-0.03em] mb-5">
          The engine acts on the clear cases. Humans see only what needs them.
          Every claim is <em className="text-accent italic">traceable</em>.
        </h1>
        <p className="text-[15px] text-ink-2 leading-relaxed mb-10 max-w-[620px]">
          Nine assessment modules run in parallel on every campaign at intake —
          halal screening, zakat verification against LaunchGood policy, fraud
          and sanctions, content quality, and crisis-cluster dedup — then
          synthesize a routing decision. Mechanical, policy-determined cases
          auto-execute. The rest reach a reviewer with the reasoning already laid out.
        </p>
        <div className="flex gap-4">
          <Link
            href="/operator/queue"
            className="bg-ink text-bg no-underline text-[14px] px-6 py-3 rounded-sm hover:bg-accent transition-colors"
          >
            Operator queue →
          </Link>
          <Link
            href="/organizer/create"
            className="bg-transparent text-ink border border-hairline-strong no-underline text-[14px] px-6 py-3 rounded-sm hover:border-ink transition-colors"
          >
            Start a campaign
          </Link>
          <Link
            href="/operator/auto-decisions"
            className="bg-transparent text-ink-2 no-underline text-[14px] px-6 py-3 rounded-sm hover:text-ink transition-colors"
          >
            Auto-decision audit
          </Link>
        </div>
      </div>
    </Shell>
  );
}

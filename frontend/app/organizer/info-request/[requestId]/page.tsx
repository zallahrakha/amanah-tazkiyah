"use client";

import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "next/navigation";
import Link from "next/link";
import { useState } from "react";
import { api } from "@/lib/api";
import { Shell } from "@/components/ui/Shell";
import { Button } from "@/components/ui/Button";
import type { InfoRequestItem } from "@/lib/types";

const fieldCls =
  "w-full bg-surface border border-hairline rounded-sm px-3 py-2.5 text-[14px] text-ink placeholder:text-ink-4 focus:outline-none focus:border-accent transition-colors";

function ItemField({ item }: { item: InfoRequestItem }) {
  const isFile = item.accepts_formats.some((f) =>
    /pdf|jpg|jpeg|png|image|doc/i.test(f),
  );
  return (
    <div className="bg-surface border border-hairline rounded-sm px-7 py-6">
      <div className="text-[15px] text-ink font-medium mb-1.5">
        {item.description}
      </div>
      {item.accepts_formats.length > 0 && (
        <div className="mono text-[11px] text-ink-3 mb-4">
          Accepted: {item.accepts_formats.join(", ")}
        </div>
      )}
      {isFile ? (
        <label className="flex items-center justify-center gap-3 border border-dashed border-hairline-strong rounded-sm px-4 py-6 cursor-pointer hover:border-ink-3 transition-colors text-ink-3 text-[14px]">
          <span>Tap to upload — or drag a file here</span>
          <input type="file" className="hidden" />
        </label>
      ) : (
        <textarea
          className={`${fieldCls} min-h-[90px] resize-y`}
          placeholder="Type your reply here…"
        />
      )}
    </div>
  );
}

export default function InfoRequestPage({
  params,
}: {
  params: { requestId: string };
}) {
  const searchParams = useSearchParams();
  const campaign = searchParams.get("campaign");
  const [sent, setSent] = useState(false);

  const { data, isLoading, error } = useQuery({
    queryKey: ["campaign", campaign],
    queryFn: () => api.campaign(campaign as string),
    enabled: !!campaign,
  });

  // No campaign id in the URL — guide them back.
  if (!campaign) {
    return (
      <Shell opId="organizer · demo" crumbs={<span>We need a little more</span>}>
        <div className="max-w-[560px] py-16 fade-up">
          <h1 className="font-display text-[28px] font-light mb-3">
            Open this from your fundraiser
          </h1>
          <p className="font-display italic text-[15px] text-ink-2">
            Please open this request from your{" "}
            <span className="text-ink">status page</span> so we can bring up the
            right fundraiser for you.
          </p>
        </div>
      </Shell>
    );
  }

  if (sent) {
    return (
      <Shell opId="organizer · demo" crumbs={<span>We received your reply</span>}>
        <div className="max-w-[600px] mx-auto py-24 text-center fade-up">
          <div
            className="w-2 h-2 rounded-full bg-accent mx-auto mb-8"
            style={{ animation: "pulse 2s infinite" }}
          />
          <h1 className="font-display italic text-[32px] font-light tracking-[-0.025em] mb-4">
            JazakAllah khair — we've got it
          </h1>
          <p className="font-display text-[17px] text-ink-2 leading-relaxed mb-8">
            Thank you for getting this to us so quickly. We'll review your reply
            and be back to you within the hour, inshaAllah.
          </p>
          <Link
            href={`/organizer/status/${campaign}`}
            className="no-underline"
          >
            <Button variant="primary" className="px-5 py-2.5">
              Back to your fundraiser
            </Button>
          </Link>
        </div>
      </Shell>
    );
  }

  if (isLoading) {
    return (
      <Shell opId="organizer · demo" crumbs={<span>We need a little more</span>}>
        <p className="text-ink-3 py-12">Loading…</p>
      </Shell>
    );
  }

  const info = data?.pending_info_request;
  if (error || !data || !info) {
    return (
      <Shell opId="organizer · demo" crumbs={<span>We need a little more</span>}>
        <div className="max-w-[560px] py-16 fade-up">
          <h1 className="font-display text-[28px] font-light mb-3">
            Nothing needed right now
          </h1>
          <p className="font-display italic text-[15px] text-ink-2">
            There's no open request on this fundraiser.{" "}
            <Link
              href={`/organizer/status/${campaign}`}
              className="text-accent-ink underline"
            >
              Back to your status page
            </Link>
            .
          </p>
        </div>
      </Shell>
    );
  }

  return (
    <Shell opId="organizer · demo" crumbs={<span>We need a little more</span>}>
      <div className="max-w-[720px] mx-auto">
        <div className="mb-8 fade-up">
          <h1 className="font-display text-[34px] font-light tracking-[-0.025em] mb-2">
            Almost there
          </h1>
          <p className="font-display italic text-[15px] text-ink-3">
            A few quick details and we'll get your fundraiser live.
          </p>
        </div>

        {/* Warm draft message from the team */}
        {info.draft_message && (
          <div className="bg-surface-warm border border-hairline rounded-sm px-8 py-7 mb-8 fade-up">
            <div className="font-display text-[16px] text-ink leading-relaxed whitespace-pre-line max-w-[600px]">
              {info.draft_message}
            </div>
          </div>
        )}

        {/* Response form */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            setSent(true);
          }}
          className="flex flex-col gap-4 fade-up"
        >
          {info.items.map((item, i) => (
            <ItemField key={i} item={item} />
          ))}

          <div>
            <label className="mono text-[11px] uppercase tracking-[0.08em] text-ink-3 mb-2 block">
              Anything you'd like us to know (optional)
            </label>
            <textarea
              className={`${fieldCls} min-h-[80px] resize-y`}
              placeholder="A note to our team…"
            />
          </div>

          <div className="flex items-center gap-4 mt-3 mb-16">
            <Button type="submit" variant="primary" className="px-6 py-3">
              Send to LaunchGood
            </Button>
            <span className="font-display italic text-[13px] text-ink-3">
              We'll be back to you within the hour.
            </span>
          </div>
        </form>
      </div>
    </Shell>
  );
}

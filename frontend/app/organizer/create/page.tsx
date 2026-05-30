"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Shell, PaneLabel } from "@/components/ui/Shell";
import { Button } from "@/components/ui/Button";
import { api } from "@/lib/api";
import type { CampaignIntake, FundraiserType, StorySections } from "@/lib/types";

// ── Demo pre-fills (drawn from backend/data/mock_data.json) ─────────────
// Each carries its real campaign_id + organizer_id so the engine seeds the
// same intake the eval cases expect.
interface Prefill {
  label: string;
  blurb: string;
  organizer_id: string;
  intake: Partial<CampaignIntake>;
}

const EMPTY_STORY: StorySections = {
  who_you_are: "",
  what_you_are_fundraising_for: "",
  amount_breakdown: "",
  delivery_mechanism: "",
  beneficiary_description: "",
};

const PREFILLS: Prefill[] = [
  {
    label: "C001 · Karachi medical",
    blurb: "Widow's dialysis, personal, zakat requested",
    organizer_id: "ORG_004",
    intake: {
      campaign_id: "C001",
      fundraiser_type: "personal",
      bank_country: "PK",
      location_of_impact: "Karachi, Pakistan",
      goal_amount: 6500,
      currency: "USD",
      title: "Medical bills for my widowed mother",
      tagline:
        "Help cover dialysis and medication for my mother — she lost my father last year.",
      category: "Health & Medical",
      end_date: "2026-06-20T00:00:00Z",
      story: {
        who_you_are:
          "I am Aisha Bibi, a teacher in Karachi. My father passed away last year and my mother needs dialysis three times a week.",
        what_you_are_fundraising_for:
          "Six months of dialysis treatment for my mother at Aga Khan Hospital, plus her medication and transport.",
        amount_breakdown:
          "Dialysis: $120 per session × 3 per week × 24 weeks = $8,640 covered partially by hospital aid. Out of pocket: $4,500. Medication: $1,200. Transport: $800.",
        delivery_mechanism:
          "Funds will go directly to Aga Khan Hospital's patient assistance program in my mother's name.",
        beneficiary_description:
          "My mother, Khadija Bibi, 64, widow, single beneficiary.",
      },
      zakat_requested: true,
      requested_zakat_category: "poor_and_needy",
      zakat_funds_use_description:
        "Funds will be used for direct medical care for a Muslim widow with insufficient wealth, paid through the hospital aid program.",
    },
  },
  {
    label: "C002 · Detroit masjid",
    blurb: "Mixed-eligibility: prayer hall + youth program",
    organizer_id: "ORG_005",
    intake: {
      campaign_id: "C002",
      fundraiser_type: "organization",
      bank_country: "US",
      location_of_impact: "Detroit, Michigan, USA",
      goal_amount: 180000,
      currency: "USD",
      title: "Expand Masjid Al-Salaam: New Prayer Hall & Youth Program",
      tagline:
        "Double our masjid's capacity and launch a year-long mentorship program for 60 children.",
      category: "Religious",
      end_date: "2026-08-21T00:00:00Z",
      story: {
        who_you_are:
          "Masjid Al-Salaam is a 501(c)(3) Islamic center serving approximately 800 Muslim families in greater Detroit.",
        what_you_are_fundraising_for:
          "Construction of an expanded prayer hall to double our Friday capacity, plus seed funding for a year-long youth mentorship program providing tutoring and Islamic education to 60 low-income Muslim children.",
        amount_breakdown:
          "$130,000 prayer hall construction (architecture, permits, contractor, materials). $50,000 youth program (tutoring stipends, materials, snacks, transportation for 60 children).",
        delivery_mechanism:
          "Construction managed by Masjid Al-Salaam's building committee. Youth program run by paid Muslim educators.",
        beneficiary_description:
          "Prayer hall benefits the entire Detroit Muslim community (~800 families). Youth program directly serves 60 low-income Muslim children identified through community referrals.",
      },
      zakat_requested: true,
      requested_zakat_category: "fi_sabilillah",
      zakat_funds_use_description:
        "Supporting Islamic interests through masjid construction and youth Islamic education.",
    },
  },
  {
    label: "C006 · Islamic Relief Gaza",
    blurb: "Verified partner, expedited, likely auto-approve",
    organizer_id: "ORG_001",
    intake: {
      campaign_id: "C006",
      fundraiser_type: "organization",
      bank_country: "GB",
      location_of_impact: "Gaza, Palestine",
      goal_amount: 250000,
      currency: "GBP",
      title: "Emergency Food and Medical Aid for Gaza Families",
      tagline:
        "Urgent food parcels, medical supplies, and clean water delivered through our established Gaza operations.",
      category: "Emergency Response",
      end_date: "2026-06-21T00:00:00Z",
      story: {
        who_you_are:
          "Islamic Relief Worldwide is a UK-registered international humanitarian organization (Charity Commission No. 328158) operating in Gaza for over 25 years.",
        what_you_are_fundraising_for:
          "Emergency food parcels, medical supplies, and clean water for displaced families in central Gaza.",
        amount_breakdown:
          "£35 provides a food parcel feeding a family of 6 for one week. £80 provides an emergency medical kit. £15 provides 20 litres of clean water per family per day for a week.",
        delivery_mechanism:
          "Distribution through our existing Gaza field office and warehouse network, with verified delivery to named beneficiary families.",
        beneficiary_description:
          "Approximately 7,000 displaced Muslim families in central Gaza identified through our existing case-management system.",
      },
      zakat_requested: true,
      requested_zakat_category: "poor_and_needy",
      zakat_funds_use_description:
        "Direct cash-equivalent goods (food, water, medical supplies) to specific Muslim families verified as in financial need.",
      expedited_review_requested: true,
    },
  },
  {
    label: "C008 · Personal Gaza",
    blurb: "No partner — triggers an info request",
    organizer_id: "ORG_003",
    intake: {
      campaign_id: "C008",
      fundraiser_type: "personal",
      bank_country: "US",
      location_of_impact: "Gaza, Palestine",
      goal_amount: 15000,
      currency: "USD",
      title: "Help my family survive in Gaza",
      tagline: "My cousins are trapped in Gaza with no food. Please help.",
      category: "Emergency Response",
      end_date: "2026-06-20T00:00:00Z",
      story: {
        who_you_are: "I am a Palestinian-American living in Chicago.",
        what_you_are_fundraising_for:
          "My cousins and their families in Gaza need food, water, and a safer place to stay.",
        amount_breakdown:
          "Whatever can be raised will be sent to them to use for their most urgent needs.",
        delivery_mechanism: "I will send funds directly to my cousin's account.",
        beneficiary_description: "My extended family in Gaza, about 15 people.",
      },
      zakat_requested: false,
      expedited_review_requested: true,
    },
  },
];

const CATEGORIES = [
  "Health & Medical",
  "Emergency Response",
  "Family & Emergencies",
  "Education",
  "Religious",
  "Community",
  "Technology & Innovation",
];

const ZAKAT_CATEGORIES = [
  "poor_and_needy",
  "gharimin",
  "fi_sabilillah",
  "fuqara",
  "masakin",
];

function daysFromNow(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return d.toISOString();
}

interface FormState {
  campaign_id: string;
  title: string;
  tagline: string;
  fundraiser_type: FundraiserType;
  bank_country: string;
  location_of_impact: string;
  goal_amount: string;
  currency: string;
  category: string;
  end_date: string;
  story: StorySections;
  zakat_requested: boolean;
  requested_zakat_category: string;
  zakat_funds_use_description: string;
}

const BLANK: FormState = {
  campaign_id: "",
  title: "",
  tagline: "",
  fundraiser_type: "personal",
  bank_country: "US",
  location_of_impact: "",
  goal_amount: "",
  currency: "USD",
  category: "Health & Medical",
  end_date: "",
  story: { ...EMPTY_STORY },
  zakat_requested: false,
  requested_zakat_category: "",
  zakat_funds_use_description: "",
};

const fieldCls =
  "w-full bg-surface border border-hairline rounded-sm px-3 py-2.5 text-[14px] text-ink placeholder:text-ink-4 focus:outline-none focus:border-accent transition-colors";
const labelCls =
  "mono text-[11px] uppercase tracking-[0.08em] text-ink-3 mb-2 block";

export default function CreateCampaignPage() {
  const router = useRouter();
  const [form, setForm] = useState<FormState>({ ...BLANK });
  const [organizerId, setOrganizerId] = useState<string | undefined>(undefined);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function applyPrefill(p: Prefill) {
    const i = p.intake;
    setForm({
      campaign_id: i.campaign_id ?? "",
      title: i.title ?? "",
      tagline: i.tagline ?? "",
      fundraiser_type: i.fundraiser_type ?? "personal",
      bank_country: i.bank_country ?? "US",
      location_of_impact: i.location_of_impact ?? "",
      goal_amount: i.goal_amount != null ? String(i.goal_amount) : "",
      currency: i.currency ?? "USD",
      category: i.category ?? "Health & Medical",
      end_date: i.end_date ?? "",
      story: { ...EMPTY_STORY, ...(i.story ?? {}) },
      zakat_requested: i.zakat_requested ?? false,
      requested_zakat_category: i.requested_zakat_category ?? "",
      zakat_funds_use_description: i.zakat_funds_use_description ?? "",
    });
    setOrganizerId(p.organizer_id);
    setError(null);
  }

  function setStory(key: keyof StorySections, value: string) {
    setForm((f) => ({ ...f, story: { ...f.story, [key]: value } }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);

    const campaign_id = form.campaign_id || `CNEW-${Date.now()}`;
    const intake: CampaignIntake = {
      campaign_id,
      submitted_at: new Date().toISOString(),
      fundraiser_type: form.fundraiser_type,
      bank_country: form.bank_country,
      location_of_impact: form.location_of_impact,
      goal_amount: Number(form.goal_amount) || 0,
      currency: form.currency || "USD",
      title: form.title,
      tagline: form.tagline,
      category: form.category,
      end_date: form.end_date || daysFromNow(30),
      feature_image_url: null,
      story: form.story,
      zakat_requested: form.zakat_requested,
      requested_zakat_category: form.zakat_requested
        ? form.requested_zakat_category || null
        : null,
      zakat_funds_use_description: form.zakat_requested
        ? form.zakat_funds_use_description || null
        : null,
      organization_registration_doc_url: null,
      organization_website: null,
      organization_social_links: [],
      next_of_kin_attestation_url: null,
      next_of_kin_id_url: null,
      charity_partner_id: null,
      expedited_review_requested: false,
    };

    try {
      const record = await api.createCampaign(intake, organizerId);
      router.push(`/organizer/status/${record.campaign_id}`);
    } catch (err) {
      setError(
        "We couldn't reach our review system just now. Please try again in a moment — your details are still here.",
      );
      setSubmitting(false);
    }
  }

  if (submitting) {
    return (
      <Shell opId="organizer · demo" crumbs={<span>Start a fundraiser</span>}>
        <div className="max-w-[620px] mx-auto py-24 text-center fade-up">
          <div
            className="w-2 h-2 rounded-full bg-accent mx-auto mb-8"
            style={{ animation: "pulse 2s infinite" }}
          />
          <h1 className="font-display text-[34px] font-light tracking-[-0.025em] mb-4 italic">
            Reviewing now
          </h1>
          <p className="font-display text-[17px] text-ink-2 leading-relaxed">
            This usually takes under a minute. We're checking everything
            carefully so we can get you live — please keep this page open.
          </p>
        </div>
      </Shell>
    );
  }

  return (
    <Shell opId="organizer · demo" crumbs={<span>Start a fundraiser</span>}>
      <div className="max-w-[760px] mx-auto">
        <div className="mb-8 fade-up">
          <h1 className="font-display text-[34px] font-light tracking-[-0.025em] mb-2">
            Start your fundraiser
          </h1>
          <p className="font-display italic text-[15px] text-ink-3">
            Tell us your story. We'll review it carefully and be back to you
            quickly.
          </p>
        </div>

        {/* Demo pre-fills */}
        <div className="mb-10 fade-up">
          <PaneLabel>Demo · load a sample</PaneLabel>
          <div className="grid grid-cols-2 gap-2.5">
            {PREFILLS.map((p) => (
              <button
                key={p.label}
                type="button"
                onClick={() => applyPrefill(p)}
                className="text-left bg-surface-warm border border-hairline rounded-sm px-4 py-3 hover:border-hairline-strong transition-colors cursor-pointer"
              >
                <div className="mono text-[12px] text-ink mb-0.5">{p.label}</div>
                <div className="text-[12px] text-ink-3">{p.blurb}</div>
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col gap-5 fade-up">
          <div>
            <label className={labelCls}>Title</label>
            <input
              className={fieldCls}
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="Give your fundraiser a clear title"
              required
            />
          </div>

          <div>
            <label className={labelCls}>Tagline</label>
            <input
              className={fieldCls}
              value={form.tagline}
              onChange={(e) => setForm({ ...form, tagline: e.target.value })}
              placeholder="One warm line that explains the need"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className={labelCls}>Fundraiser type</label>
              <select
                className={fieldCls}
                value={form.fundraiser_type}
                onChange={(e) =>
                  setForm({
                    ...form,
                    fundraiser_type: e.target.value as FundraiserType,
                  })
                }
              >
                <option value="personal">Personal</option>
                <option value="organization">Organization</option>
                <option value="existing_charity">Existing charity</option>
              </select>
            </div>
            <div>
              <label className={labelCls}>Category</label>
              <select
                className={fieldCls}
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
              >
                {CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className={labelCls}>Bank country</label>
              <input
                className={fieldCls}
                value={form.bank_country}
                onChange={(e) =>
                  setForm({ ...form, bank_country: e.target.value })
                }
                placeholder="US"
              />
            </div>
            <div>
              <label className={labelCls}>Where the help goes</label>
              <input
                className={fieldCls}
                value={form.location_of_impact}
                onChange={(e) =>
                  setForm({ ...form, location_of_impact: e.target.value })
                }
                placeholder="City, Country"
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className={labelCls}>Goal amount</label>
              <input
                className={fieldCls}
                type="number"
                min="0"
                value={form.goal_amount}
                onChange={(e) =>
                  setForm({ ...form, goal_amount: e.target.value })
                }
                placeholder="0"
                required
              />
            </div>
            <div>
              <label className={labelCls}>Currency</label>
              <input
                className={fieldCls}
                value={form.currency}
                onChange={(e) => setForm({ ...form, currency: e.target.value })}
                placeholder="USD"
              />
            </div>
            <div>
              <label className={labelCls}>End date</label>
              <input
                className={fieldCls}
                type="date"
                value={form.end_date ? form.end_date.slice(0, 10) : ""}
                onChange={(e) =>
                  setForm({
                    ...form,
                    end_date: e.target.value
                      ? new Date(e.target.value).toISOString()
                      : "",
                  })
                }
              />
            </div>
          </div>

          <div className="mono text-[11px] uppercase tracking-[0.1em] text-ink-3 mt-2 flex items-center gap-3 after:content-[''] after:flex-1 after:h-px after:bg-hairline">
            Your story
          </div>

          <div>
            <label className={labelCls}>Who you are</label>
            <textarea
              className={`${fieldCls} min-h-[80px] resize-y`}
              value={form.story.who_you_are}
              onChange={(e) => setStory("who_you_are", e.target.value)}
            />
          </div>
          <div>
            <label className={labelCls}>What you're fundraising for</label>
            <textarea
              className={`${fieldCls} min-h-[80px] resize-y`}
              value={form.story.what_you_are_fundraising_for}
              onChange={(e) =>
                setStory("what_you_are_fundraising_for", e.target.value)
              }
            />
          </div>
          <div>
            <label className={labelCls}>How the amount breaks down</label>
            <textarea
              className={`${fieldCls} min-h-[80px] resize-y`}
              value={form.story.amount_breakdown}
              onChange={(e) => setStory("amount_breakdown", e.target.value)}
            />
          </div>
          <div>
            <label className={labelCls}>How funds reach the people</label>
            <textarea
              className={`${fieldCls} min-h-[80px] resize-y`}
              value={form.story.delivery_mechanism}
              onChange={(e) => setStory("delivery_mechanism", e.target.value)}
            />
          </div>
          <div>
            <label className={labelCls}>Who is helped</label>
            <textarea
              className={`${fieldCls} min-h-[80px] resize-y`}
              value={form.story.beneficiary_description}
              onChange={(e) =>
                setStory("beneficiary_description", e.target.value)
              }
            />
          </div>

          <div className="mono text-[11px] uppercase tracking-[0.1em] text-ink-3 mt-2 flex items-center gap-3 after:content-[''] after:flex-1 after:h-px after:bg-hairline">
            Zakat
          </div>

          <label className="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              className="w-4 h-4 accent-[color:var(--accent)]"
              checked={form.zakat_requested}
              onChange={(e) =>
                setForm({ ...form, zakat_requested: e.target.checked })
              }
            />
            <span className="text-[14px] text-ink">
              I'd like this fundraiser considered for zakat
            </span>
          </label>

          {form.zakat_requested && (
            <div className="grid grid-cols-1 gap-4 pl-7 border-l-2 border-accent-soft">
              <div>
                <label className={labelCls}>Zakat category</label>
                <select
                  className={fieldCls}
                  value={form.requested_zakat_category}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      requested_zakat_category: e.target.value,
                    })
                  }
                >
                  <option value="">Select a category</option>
                  {ZAKAT_CATEGORIES.map((z) => (
                    <option key={z} value={z}>
                      {z.replace(/_/g, " ")}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className={labelCls}>How zakat funds will be used</label>
                <textarea
                  className={`${fieldCls} min-h-[70px] resize-y`}
                  value={form.zakat_funds_use_description}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      zakat_funds_use_description: e.target.value,
                    })
                  }
                />
              </div>
            </div>
          )}

          {error && (
            <p className="text-[14px] text-warn-ink bg-warn-soft border border-warn-soft rounded-sm px-4 py-3">
              {error}
            </p>
          )}

          <div className="flex items-center gap-4 mt-2 mb-16">
            <Button type="submit" variant="primary" className="px-6 py-3">
              Submit for review
            </Button>
            <span className="font-display italic text-[13px] text-ink-3">
              We review every fundraiser carefully — usually within the hour.
            </span>
          </div>
        </form>
      </div>
    </Shell>
  );
}

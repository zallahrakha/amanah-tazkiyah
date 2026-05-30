import type { CampaignIntake, CampaignIntelligenceRecord } from "./types";

// Browser calls hit the same-origin /api proxy (next.config rewrites to the
// FastAPI backend). Server components can call this too.
const BASE = "/api";

async function http<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "content-type": "application/json", ...(init?.headers || {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new Error(`${res.status} ${res.statusText}: ${body.slice(0, 200)}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => http<{ status: string; engine_version: string }>("/health"),

  queue: () => http<CampaignIntelligenceRecord[]>("/queue"),

  autoDecisions: () =>
    http<CampaignIntelligenceRecord[]>("/auto-decisions"),

  campaign: (id: string) =>
    http<CampaignIntelligenceRecord>(`/campaigns/${id}`),

  createCampaign: (intake: CampaignIntake, organizer_id = "ORG_003") =>
    http<CampaignIntelligenceRecord>("/campaigns", {
      method: "POST",
      body: JSON.stringify({ intake, organizer_id }),
    }),
};

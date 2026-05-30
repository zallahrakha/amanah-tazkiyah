"""Seed the DB from data/mock_data.json.

Loads organizers, campaigns, charity_registry, sanctions_regions. The
jurisprudence corpus is NOT embedded here — that needs a Voyage key and
is deferred (retrieval degrades to pinned-policy reasoning). Idempotent:
uses upsert on primary keys.

Run: python -m app.db.seed
"""
from __future__ import annotations

import asyncio
import json
from datetime import datetime
from pathlib import Path

from sqlalchemy import text

from app.db.session import SessionLocal


DATA = Path(__file__).resolve().parents[2] / "data" / "mock_data.json"


def _dt(value: str | None) -> datetime | None:
    """Parse an ISO date/datetime string (handles trailing Z) into a
    timezone-aware datetime for asyncpg."""
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


ORG_SQL = text("""
INSERT INTO organizers (
  id, name, email, type, country, registration_number, registry, joined_at,
  prior_campaigns, successful_payouts, refund_disputes, total_raised_usd,
  trust_score_baseline, tags, partner_corridors_approved, dispute_notes
) VALUES (
  :id, :name, :email, :type, :country, :registration_number, :registry, :joined_at,
  :prior_campaigns, :successful_payouts, :refund_disputes, :total_raised_usd,
  :trust_score_baseline, :tags, :partner_corridors_approved, :dispute_notes
)
ON CONFLICT (id) DO UPDATE SET
  prior_campaigns = EXCLUDED.prior_campaigns,
  trust_score_baseline = EXCLUDED.trust_score_baseline,
  tags = EXCLUDED.tags,
  updated_at = NOW()
""")

CAMPAIGN_SQL = text("""
INSERT INTO campaigns (
  campaign_id, organizer_id, submitted_at, fundraiser_type, bank_country,
  location_of_impact, goal_amount, currency, title, tagline, category,
  end_date, feature_image_url, story, zakat_requested, requested_zakat_category,
  zakat_funds_use_description, organization_registration_doc_url,
  organization_website, organization_social_links, next_of_kin_attestation_url,
  next_of_kin_id_url, charity_partner_id, expedited_review_requested, state
) VALUES (
  :campaign_id, :organizer_id, :submitted_at, :fundraiser_type, :bank_country,
  :location_of_impact, :goal_amount, :currency, :title, :tagline, :category,
  :end_date, :feature_image_url, CAST(:story AS JSONB), :zakat_requested,
  :requested_zakat_category, :zakat_funds_use_description,
  :organization_registration_doc_url, :organization_website,
  :organization_social_links, :next_of_kin_attestation_url, :next_of_kin_id_url,
  :charity_partner_id, :expedited_review_requested, 'submitted'
)
ON CONFLICT (campaign_id) DO NOTHING
""")

CHARITY_SQL = text("""
INSERT INTO charity_registry (
  id, name, registry, registration_number, verified, regions_of_operation,
  corridor_pre_approvals, trust_rating
) VALUES (
  :id, :name, :registry, :registration_number, :verified, :regions_of_operation,
  :corridor_pre_approvals, :trust_rating
)
ON CONFLICT (id) DO NOTHING
""")

SANCTIONS_SQL = text("""
INSERT INTO sanctions_regions (
  iso, name, program, risk_level, partner_corridor_required, notes
) VALUES (
  :iso, :name, :program, :risk_level, :partner_corridor_required, :notes
)
ON CONFLICT (iso) DO NOTHING
""")


async def seed() -> None:
    data = json.loads(DATA.read_text())
    async with SessionLocal() as s:
        for o in data["organizers"]:
            await s.execute(ORG_SQL, {
                "id": o["id"], "name": o["name"], "email": o["email"],
                "type": o["type"], "country": o["country"],
                "registration_number": o.get("registration_number"),
                "registry": o.get("registry"), "joined_at": _dt(o["joined"]),
                "prior_campaigns": o.get("prior_campaigns", 0),
                "successful_payouts": o.get("successful_payouts", 0),
                "refund_disputes": o.get("refund_disputes", 0),
                "total_raised_usd": o.get("total_raised_usd", 0),
                "trust_score_baseline": o.get("trust_score_baseline", 0.5),
                "tags": o.get("tags", []),
                "partner_corridors_approved": o.get("partner_corridors_approved", []),
                "dispute_notes": o.get("dispute_notes"),
            })

        for c in data["campaigns"]:
            await s.execute(CAMPAIGN_SQL, {
                "campaign_id": c["campaign_id"], "organizer_id": c["organizer_id"],
                "submitted_at": _dt(c["submitted_at"]),
                "fundraiser_type": c["fundraiser_type"],
                "bank_country": c["bank_country"],
                "location_of_impact": c["location_of_impact"],
                "goal_amount": c["goal_amount"], "currency": c["currency"],
                "title": c["title"], "tagline": c["tagline"],
                "category": c["category"], "end_date": _dt(c["end_date"]),
                "feature_image_url": c.get("feature_image_url"),
                "story": json.dumps(c["story"]),
                "zakat_requested": c.get("zakat_requested", False),
                "requested_zakat_category": c.get("requested_zakat_category"),
                "zakat_funds_use_description": c.get("zakat_funds_use_description"),
                "organization_registration_doc_url": c.get("organization_registration_doc_url"),
                "organization_website": c.get("organization_website"),
                "organization_social_links": c.get("organization_social_links", []),
                "next_of_kin_attestation_url": c.get("next_of_kin_attestation_url"),
                "next_of_kin_id_url": c.get("next_of_kin_id_url"),
                "charity_partner_id": c.get("charity_partner_id"),
                "expedited_review_requested": c.get("expedited_review_requested", False),
            })

        for p in data["charity_registry"]:
            await s.execute(CHARITY_SQL, {
                "id": p["id"], "name": p["name"], "registry": p["registry"],
                "registration_number": p["registration_number"],
                "verified": p["verified"],
                "regions_of_operation": p["regions_of_operation"],
                "corridor_pre_approvals": p["corridor_pre_approvals"],
                "trust_rating": p.get("trust_rating"),
            })

        for r in data["sanctions_regions"]:
            await s.execute(SANCTIONS_SQL, {
                "iso": r["iso"], "name": r["name"], "program": r["program"],
                "risk_level": r["risk_level"],
                "partner_corridor_required": r["partner_corridor_required"],
                "notes": r.get("notes"),
            })

        await s.commit()

    print(
        f"seeded: {len(data['organizers'])} organizers, "
        f"{len(data['campaigns'])} campaigns, "
        f"{len(data['charity_registry'])} partners, "
        f"{len(data['sanctions_regions'])} sanctions regions"
    )


if __name__ == "__main__":
    asyncio.run(seed())

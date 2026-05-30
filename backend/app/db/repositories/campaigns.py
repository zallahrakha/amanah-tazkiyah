"""Campaign-row persistence (the intake snapshot side)."""
from __future__ import annotations

import json

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schema import CampaignIntake


_EXISTS = text("SELECT 1 FROM campaigns WHERE campaign_id = :id")

_INSERT = text("""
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


async def campaign_exists(s: AsyncSession, campaign_id: str) -> bool:
    return (await s.execute(_EXISTS, {"id": campaign_id})).scalar_one_or_none() is not None


async def ensure_campaign(
    s: AsyncSession, intake: CampaignIntake, organizer_id: str
) -> None:
    """Insert the campaign row if it does not yet exist (e.g. a new
    organizer submission). Seeded campaigns already have rows."""
    await s.execute(_INSERT, {
        "campaign_id": intake.campaign_id,
        "organizer_id": organizer_id,
        "submitted_at": intake.submitted_at,
        "fundraiser_type": intake.fundraiser_type,
        "bank_country": intake.bank_country,
        "location_of_impact": intake.location_of_impact,
        "goal_amount": intake.goal_amount,
        "currency": intake.currency,
        "title": intake.title,
        "tagline": intake.tagline,
        "category": intake.category,
        "end_date": intake.end_date,
        "feature_image_url": intake.feature_image_url,
        "story": intake.story.model_dump_json(),
        "zakat_requested": intake.zakat_requested,
        "requested_zakat_category": intake.requested_zakat_category,
        "zakat_funds_use_description": intake.zakat_funds_use_description,
        "organization_registration_doc_url": intake.organization_registration_doc_url,
        "organization_website": intake.organization_website,
        "organization_social_links": list(intake.organization_social_links),
        "next_of_kin_attestation_url": intake.next_of_kin_attestation_url,
        "next_of_kin_id_url": intake.next_of_kin_id_url,
        "charity_partner_id": intake.charity_partner_id,
        "expedited_review_requested": intake.expedited_review_requested,
    })
    await s.commit()


__all__ = ["campaign_exists", "ensure_campaign"]

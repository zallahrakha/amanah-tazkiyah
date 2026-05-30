"""Persistence for CampaignIntelligenceRecord.

Writes the normalized assessment JSONB columns (so the functional
indexes drive queue/filter queries) plus record_json (lossless full
record for detail reconstruction). The campaign intake itself lives in
the campaigns table, seeded or inserted by the create flow.
"""
from __future__ import annotations

import json

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schema import (
    OPERATOR_QUEUE_STATES,
    CampaignIntelligenceRecord,
)


_UPSERT = text("""
INSERT INTO intelligence_records (
  campaign_id, generated_at, engine_version, state, state_updated_at,
  halal, zakat, trust, quality, cluster, routing,
  public_summary, public_zakat_badge_eligible, public_donor_toggles,
  record_json
) VALUES (
  :campaign_id, :generated_at, :engine_version, :state, :state_updated_at,
  CAST(:halal AS JSONB), CAST(:zakat AS JSONB), CAST(:trust AS JSONB),
  CAST(:quality AS JSONB), CAST(:cluster AS JSONB), CAST(:routing AS JSONB),
  :public_summary, :public_zakat_badge_eligible, :public_donor_toggles,
  CAST(:record_json AS JSONB)
)
ON CONFLICT (campaign_id) DO UPDATE SET
  generated_at = EXCLUDED.generated_at,
  state = EXCLUDED.state,
  state_updated_at = EXCLUDED.state_updated_at,
  halal = EXCLUDED.halal, zakat = EXCLUDED.zakat, trust = EXCLUDED.trust,
  quality = EXCLUDED.quality, cluster = EXCLUDED.cluster,
  routing = EXCLUDED.routing,
  public_summary = EXCLUDED.public_summary,
  public_zakat_badge_eligible = EXCLUDED.public_zakat_badge_eligible,
  public_donor_toggles = EXCLUDED.public_donor_toggles,
  record_json = EXCLUDED.record_json,
  updated_at = NOW()
""")

_SYNC_CAMPAIGN_STATE = text("""
UPDATE campaigns SET state = :state, state_updated_at = :state_updated_at,
  updated_at = NOW()
WHERE campaign_id = :campaign_id
""")


async def save_record(s: AsyncSession, record: CampaignIntelligenceRecord) -> None:
    await s.execute(_UPSERT, {
        "campaign_id": record.campaign_id,
        "generated_at": record.generated_at,
        "engine_version": record.engine_version,
        "state": record.state,
        "state_updated_at": record.state_updated_at,
        "halal": record.halal.model_dump_json(),
        "zakat": record.zakat.model_dump_json(),
        "trust": record.trust.model_dump_json(),
        "quality": record.quality.model_dump_json(),
        "cluster": record.cluster.model_dump_json(),
        "routing": record.routing.model_dump_json(),
        "public_summary": record.public_summary,
        "public_zakat_badge_eligible": record.public_zakat_badge_eligible,
        "public_donor_toggles": list(record.public_donor_toggles),
        "record_json": record.model_dump_json(),
    })
    await s.execute(_SYNC_CAMPAIGN_STATE, {
        "campaign_id": record.campaign_id,
        "state": record.state,
        "state_updated_at": record.state_updated_at,
    })
    await s.commit()


async def get_record(
    s: AsyncSession, campaign_id: str
) -> CampaignIntelligenceRecord | None:
    row = (await s.execute(
        text("SELECT record_json FROM intelligence_records WHERE campaign_id = :id"),
        {"id": campaign_id},
    )).scalar_one_or_none()
    if row is None:
        return None
    payload = row if isinstance(row, dict) else json.loads(row)
    return CampaignIntelligenceRecord.model_validate(payload)


async def list_queue(s: AsyncSession) -> list[CampaignIntelligenceRecord]:
    rows = (await s.execute(
        text("""
        SELECT record_json FROM intelligence_records
        WHERE state = ANY(:states)
        ORDER BY
          CASE routing->>'priority'
            WHEN 'urgent' THEN 0 WHEN 'high' THEN 1
            WHEN 'medium' THEN 2 ELSE 3 END,
          state_updated_at DESC
        """),
        {"states": list(OPERATOR_QUEUE_STATES)},
    )).scalars().all()
    out = []
    for row in rows:
        payload = row if isinstance(row, dict) else json.loads(row)
        out.append(CampaignIntelligenceRecord.model_validate(payload))
    return out


async def list_auto_decisions(
    s: AsyncSession, limit: int = 100
) -> list[CampaignIntelligenceRecord]:
    rows = (await s.execute(
        text("""
        SELECT record_json FROM intelligence_records
        WHERE (routing->>'auto_executable')::boolean = true
        ORDER BY generated_at DESC
        LIMIT :limit
        """),
        {"limit": limit},
    )).scalars().all()
    out = []
    for row in rows:
        payload = row if isinstance(row, dict) else json.loads(row)
        out.append(CampaignIntelligenceRecord.model_validate(payload))
    return out


__all__ = ["save_record", "get_record", "list_queue", "list_auto_decisions"]

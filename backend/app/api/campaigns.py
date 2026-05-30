"""Campaign endpoints: submit (runs the engine), fetch, list queue,
audit feed."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.repositories import campaigns as campaign_repo
from app.db.repositories import records as record_repo
from app.db.session import get_session
from app.engine.orchestration import process_intake
from app.models.schema import CampaignIntake, CampaignIntelligenceRecord

router = APIRouter(prefix="/v1", tags=["campaigns"])


class CreateCampaignRequest(BaseModel):
    intake: CampaignIntake
    organizer_id: str = "ORG_003"  # demo default for new submissions


@router.post("/campaigns", response_model=CampaignIntelligenceRecord)
async def create_campaign(
    body: CreateCampaignRequest,
    s: AsyncSession = Depends(get_session),
) -> CampaignIntelligenceRecord:
    """Submit a campaign. Ensures the intake row exists, runs the full
    engine pipeline (auto-actions fire if authorized), persists and
    returns the intelligence record."""
    await campaign_repo.ensure_campaign(s, body.intake, body.organizer_id)
    record = await process_intake(body.intake)
    await record_repo.save_record(s, record)
    return record


@router.get("/campaigns/{campaign_id}", response_model=CampaignIntelligenceRecord)
async def get_campaign(
    campaign_id: str,
    s: AsyncSession = Depends(get_session),
) -> CampaignIntelligenceRecord:
    record = await record_repo.get_record(s, campaign_id)
    if record is None:
        raise HTTPException(404, f"no intelligence record for {campaign_id}")
    return record


@router.get("/queue", response_model=list[CampaignIntelligenceRecord])
async def get_queue(
    s: AsyncSession = Depends(get_session),
) -> list[CampaignIntelligenceRecord]:
    return await record_repo.list_queue(s)


@router.get("/auto-decisions", response_model=list[CampaignIntelligenceRecord])
async def get_auto_decisions(
    s: AsyncSession = Depends(get_session),
) -> list[CampaignIntelligenceRecord]:
    return await record_repo.list_auto_decisions(s)


__all__ = ["router"]

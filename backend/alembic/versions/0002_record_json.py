"""add record_json to intelligence_records for lossless reconstruction

Revision ID: 0002_record_json
Revises: 0001_initial_schema
Create Date: 2026-05-23

The normalized JSONB columns (halal, zakat, ...) power the functional
indexes used by queue/filter queries. record_json stores the full
CampaignIntelligenceRecord (including intake_snapshot, pending_info_request,
info_response_history) so the detail endpoint can rebuild the Pydantic
model losslessly without re-joining every child table.
"""
from alembic import op
import sqlalchemy as sa


revision = "0002_record_json"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "intelligence_records",
        sa.Column("record_json", sa.dialects.postgresql.JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("intelligence_records", "record_json")

"""Phase 6B: agricultural (Karnataka mandi) schema — additive only.

Does not touch any existing grocery table. Creates agri_districts,
agri_commodities, agri_ingestion_runs, agri_markets, agri_price_observations.

Revision ID: 0004
Revises: 0003
Create Date: 2026-10-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


agri_ingestion_status = sa.Enum("running", "succeeded", "partial", "failed", name="agri_ingestion_status")


def upgrade() -> None:
    op.create_table(
        "agri_districts",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "agri_commodities",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "agri_ingestion_runs",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", agri_ingestion_status, nullable=False, server_default="running"),
        sa.Column("records_fetched", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("records_inserted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("records_updated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("records_skipped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("anomalous_records", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("failed_requests", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("markets_attempted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("markets_failed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("source_latest_observation_date", sa.Date(), nullable=True),
        sa.Column("error_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "agri_markets",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("district_id", sa.BigInteger(), sa.ForeignKey("agri_districts.id"), nullable=True),
        sa.Column("name", sa.String(150), nullable=False, unique=True),
        sa.Column("state", sa.String(100), nullable=False, server_default="Karnataka"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_agri_markets_district_id", "agri_markets", ["district_id"])

    op.create_table(
        "agri_price_observations",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("market_id", sa.BigInteger(), sa.ForeignKey("agri_markets.id"), nullable=False),
        sa.Column("commodity_id", sa.BigInteger(), sa.ForeignKey("agri_commodities.id"), nullable=False),
        sa.Column("district_id", sa.BigInteger(), sa.ForeignKey("agri_districts.id"), nullable=True),
        sa.Column("variety", sa.String(150), nullable=False, server_default=""),
        sa.Column("grade", sa.String(100), nullable=False, server_default=""),
        sa.Column("arrival_date", sa.Date(), nullable=False),
        sa.Column("min_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("max_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("modal_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("is_anomalous", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("anomaly_reason", sa.String(255), nullable=True),
        sa.Column("source_name", sa.String(50), nullable=False, server_default="mandi-api"),
        sa.Column("upstream_record_id", sa.BigInteger(), nullable=True),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "ingestion_run_id", sa.BigInteger(), sa.ForeignKey("agri_ingestion_runs.id"), nullable=True
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint(
            "market_id", "commodity_id", "variety", "grade", "arrival_date",
            name="uq_agri_observation_natural_key",
        ),
    )
    op.create_index("ix_agri_obs_market_id", "agri_price_observations", ["market_id"])
    op.create_index("ix_agri_obs_commodity_id", "agri_price_observations", ["commodity_id"])
    op.create_index("ix_agri_obs_district_id", "agri_price_observations", ["district_id"])
    op.create_index("ix_agri_obs_arrival_date", "agri_price_observations", ["arrival_date"])
    op.create_index("ix_agri_obs_upstream_record_id", "agri_price_observations", ["upstream_record_id"])
    op.create_index("ix_agri_obs_ingestion_run_id", "agri_price_observations", ["ingestion_run_id"])
    op.create_index(
        "ix_agri_obs_market_commodity_date",
        "agri_price_observations",
        ["market_id", "commodity_id", "arrival_date"],
    )
    op.create_index(
        "ix_agri_obs_district_date", "agri_price_observations", ["district_id", "arrival_date"]
    )
    op.create_index(
        "ix_agri_obs_commodity_date", "agri_price_observations", ["commodity_id", "arrival_date"]
    )


def downgrade() -> None:
    op.drop_table("agri_price_observations")
    op.drop_table("agri_markets")
    op.drop_table("agri_ingestion_runs")
    op.drop_table("agri_commodities")
    op.drop_table("agri_districts")

    bind = op.get_bind()
    agri_ingestion_status.drop(bind, checkfirst=True)

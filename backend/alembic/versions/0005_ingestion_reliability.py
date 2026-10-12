"""Phase 6C: ingestion reliability/coverage accounting + crawl checkpoints.

Additive only — adds columns to agri_ingestion_runs and a new
agri_market_crawl_status table. Does not touch any existing table (agri_*
or grocery).

Revision ID: 0005
Revises: 0004
Create Date: 2026-10-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


agri_crawl_status = sa.Enum("pending", "completed", "partial", "failed", name="agri_crawl_status")


def upgrade() -> None:
    for column, default in [
        ("markets_discovered", "0"),
        ("markets_completed", "0"),
        ("markets_partial", "0"),
        ("markets_skipped_budget", "0"),
        ("unique_records_fetched", "0"),
        ("records_unchanged", "0"),
        ("records_rejected", "0"),
        ("failed_requests_timeout", "0"),
        ("failed_requests_5xx", "0"),
        ("failed_requests_429", "0"),
        ("failed_requests_other", "0"),
    ]:
        op.add_column(
            "agri_ingestion_runs", sa.Column(column, sa.Integer(), nullable=False, server_default=default)
        )
    op.add_column(
        "agri_ingestion_runs",
        sa.Column("full_coverage_achieved", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column("agri_ingestion_runs", sa.Column("remaining_incomplete_work", sa.Text(), nullable=True))

    op.create_table(
        "agri_market_crawl_status",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("market_name", sa.String(150), nullable=False, unique=True),
        sa.Column("status", agri_crawl_status, nullable=False, server_default="pending"),
        sa.Column("last_attempted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "last_run_id", sa.BigInteger(), sa.ForeignKey("agri_ingestion_runs.id"), nullable=True
        ),
        sa.Column("records_last_seen", sa.Integer(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_agri_market_crawl_status_name", "agri_market_crawl_status", ["market_name"])
    op.create_index("ix_agri_market_crawl_status_status", "agri_market_crawl_status", ["status"])


def downgrade() -> None:
    op.drop_table("agri_market_crawl_status")
    bind = op.get_bind()
    agri_crawl_status.drop(bind, checkfirst=True)

    for column in [
        "remaining_incomplete_work",
        "full_coverage_achieved",
        "failed_requests_other",
        "failed_requests_429",
        "failed_requests_5xx",
        "failed_requests_timeout",
        "records_rejected",
        "records_unchanged",
        "unique_records_fetched",
        "markets_skipped_budget",
        "markets_partial",
        "markets_completed",
        "markets_discovered",
    ]:
        op.drop_column("agri_ingestion_runs", column)

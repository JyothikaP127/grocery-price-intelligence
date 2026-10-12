"""Phase 7A: agricultural watchlist table.

Additive only — one new table, FKs to users/agri_commodities/agri_markets.
Touches nothing existing (grocery or agri).

Revision ID: 0007
Revises: 0006
Create Date: 2026-10-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0007"
down_revision: Union[str, None] = "0006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


agri_watch_type = sa.Enum("commodity", "market", "commodity_market_pair", name="agri_watch_type")


def upgrade() -> None:
    op.create_table(
        "agri_watchlist_items",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("watch_type", agri_watch_type, nullable=False),
        sa.Column("commodity_id", sa.BigInteger(), sa.ForeignKey("agri_commodities.id"), nullable=True),
        sa.Column("market_id", sa.BigInteger(), sa.ForeignKey("agri_markets.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint(
            "user_id", "watch_type", "commodity_id", "market_id", name="uq_agri_watchlist_item"
        ),
    )
    op.create_index("ix_agri_watchlist_items_user_id", "agri_watchlist_items", ["user_id"])


def downgrade() -> None:
    op.drop_table("agri_watchlist_items")
    bind = op.get_bind()
    agri_watch_type.drop(bind, checkfirst=True)

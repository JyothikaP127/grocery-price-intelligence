"""Phase 6F: per-commodity subdivision checkpoint.

Root cause (Phase 6F investigation): a 'partial' market's commodity
subdivision list was recomputed from scratch every run with no memory of
which commodities were already fetched, so repeated runs re-fetched the
same ~60 commodities from the start every time instead of continuing —
starving all other untouched markets of budget. This column lets a
resumed run skip commodities already covered for a given market.

Additive only — one nullable column on the existing agri_market_crawl_status
table. Touches nothing else.

Revision ID: 0006
Revises: 0005
Create Date: 2026-10-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006"
down_revision: Union[str, None] = "0005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "agri_market_crawl_status", sa.Column("subdivided_commodities", sa.Text(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("agri_market_crawl_status", "subdivided_commodities")

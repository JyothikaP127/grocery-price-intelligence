"""Phase 4: shopping_lists/items updated_at + item uniqueness

Revision ID: 0003
Revises: 0002
Create Date: 2026-10-12

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "shopping_lists",
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.add_column(
        "shopping_list_items",
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint(
        "uq_shopping_list_item_list_product", "shopping_list_items", ["shopping_list_id", "product_id"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_shopping_list_item_list_product", "shopping_list_items", type_="unique")
    op.drop_column("shopping_list_items", "updated_at")
    op.drop_column("shopping_lists", "updated_at")

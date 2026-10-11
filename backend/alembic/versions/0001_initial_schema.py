"""initial schema: users, categories, areas, products, price_sources, prices,
favorites, shopping_lists, shopping_list_items, price_submissions

Revision ID: 0001
Revises:
Create Date: 2026-10-11

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


user_role = sa.Enum("user", "admin", name="user_role")
source_type = sa.Enum(
    "online_retailer", "supermarket_chain", "grocery_platform", "manual_curated", "api_integration",
    name="source_type",
)
data_source_type = sa.Enum(
    "seed_synthetic", "admin_manual", "user_submission", "api_integration", name="data_source_type"
)
submission_status = sa.Enum("pending", "approved", "rejected", name="submission_status")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=True),
        sa.Column("role", user_role, nullable=False, server_default="user"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "categories",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("parent_category_id", sa.BigInteger(), sa.ForeignKey("categories.id"), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "areas",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("city", sa.String(100), nullable=False, server_default="Bengaluru"),
        sa.Column("state", sa.String(100), nullable=False, server_default="Karnataka"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name", "city", name="uq_area_name_city"),
    )

    op.create_table(
        "price_sources",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False, unique=True),
        sa.Column("source_type", source_type, nullable=False),
        sa.Column("website_url", sa.String(500), nullable=True),
        sa.Column("description", sa.String(500), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "products",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("category_id", sa.BigInteger(), sa.ForeignKey("categories.id"), nullable=False),
        sa.Column("brand", sa.String(100), nullable=True),
        sa.Column("quantity", sa.Numeric(10, 3), nullable=False),
        sa.Column("unit", sa.String(20), nullable=False),
        sa.Column("normalized_quantity", sa.Numeric(10, 3), nullable=True),
        sa.Column("normalized_unit", sa.String(10), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("description", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_products_name", "products", ["name"])
    op.create_index("ix_products_category_id", "products", ["category_id"])

    op.create_table(
        "prices",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("product_id", sa.BigInteger(), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("source_id", sa.BigInteger(), sa.ForeignKey("price_sources.id"), nullable=False),
        sa.Column("area_id", sa.BigInteger(), sa.ForeignKey("areas.id"), nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_source_type", data_source_type, nullable=False, server_default="seed_synthetic"),
        sa.Column("source_reference", sa.String(255), nullable=True),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("price >= 0", name="ck_prices_price_non_negative"),
    )
    op.create_index("ix_prices_product_id", "prices", ["product_id"])
    op.create_index("ix_prices_source_id", "prices", ["source_id"])
    op.create_index("ix_prices_area_id", "prices", ["area_id"])
    op.create_index("ix_prices_recorded_at", "prices", ["recorded_at"])
    op.create_index(
        "ix_prices_product_area_recorded", "prices", ["product_id", "area_id", "recorded_at"]
    )

    op.create_table(
        "favorites",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("product_id", sa.BigInteger(), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", "product_id", name="uq_favorite_user_product"),
    )
    op.create_index("ix_favorites_user_id", "favorites", ["user_id"])
    op.create_index("ix_favorites_product_id", "favorites", ["product_id"])

    op.create_table(
        "shopping_lists",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_shopping_lists_user_id", "shopping_lists", ["user_id"])

    op.create_table(
        "shopping_list_items",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("shopping_list_id", sa.BigInteger(), sa.ForeignKey("shopping_lists.id"), nullable=False),
        sa.Column("product_id", sa.BigInteger(), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("quantity", sa.Numeric(10, 2), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("quantity > 0", name="ck_shopping_list_items_quantity_positive"),
    )
    op.create_index("ix_shopping_list_items_shopping_list_id", "shopping_list_items", ["shopping_list_id"])
    op.create_index("ix_shopping_list_items_product_id", "shopping_list_items", ["product_id"])

    op.create_table(
        "price_submissions",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("product_id", sa.BigInteger(), sa.ForeignKey("products.id"), nullable=False),
        sa.Column("area_id", sa.BigInteger(), sa.ForeignKey("areas.id"), nullable=False),
        sa.Column("source_id", sa.BigInteger(), sa.ForeignKey("price_sources.id"), nullable=True),
        sa.Column("proposed_source_name", sa.String(150), nullable=True),
        sa.Column("submitted_price", sa.Numeric(10, 2), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="INR"),
        sa.Column("note", sa.String(500), nullable=True),
        sa.Column("status", submission_status, nullable=False, server_default="pending"),
        sa.Column("reviewed_by", sa.BigInteger(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("admin_notes", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("submitted_price >= 0", name="ck_price_submissions_price_non_negative"),
    )
    op.create_index("ix_price_submissions_user_id", "price_submissions", ["user_id"])
    op.create_index("ix_price_submissions_product_id", "price_submissions", ["product_id"])
    op.create_index("ix_price_submissions_area_id", "price_submissions", ["area_id"])


def downgrade() -> None:
    op.drop_table("price_submissions")
    op.drop_table("shopping_list_items")
    op.drop_table("shopping_lists")
    op.drop_table("favorites")
    op.drop_table("prices")
    op.drop_table("products")
    op.drop_table("price_sources")
    op.drop_table("areas")
    op.drop_table("categories")
    op.drop_table("users")

    bind = op.get_bind()
    submission_status.drop(bind, checkfirst=True)
    data_source_type.drop(bind, checkfirst=True)
    source_type.drop(bind, checkfirst=True)
    user_role.drop(bind, checkfirst=True)

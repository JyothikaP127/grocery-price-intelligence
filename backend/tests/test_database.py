from sqlalchemy import inspect

from app.db.session import engine

EXPECTED_TABLES = {
    "users",
    "categories",
    "areas",
    "price_sources",
    "products",
    "prices",
    "favorites",
    "shopping_lists",
    "shopping_list_items",
    "price_submissions",
}


def test_migrations_created_all_expected_tables():
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    assert EXPECTED_TABLES.issubset(tables)


def test_prices_table_has_no_mutable_current_price_column():
    inspector = inspect(engine)
    columns = {col["name"] for col in inspector.get_columns("prices")}
    assert "current_price" not in columns
    assert "recorded_at" in columns


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

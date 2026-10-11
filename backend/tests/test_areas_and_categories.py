from app.seed.data import AREAS, CATEGORIES, PRICE_SOURCES


def test_list_areas(client):
    response = client.get("/areas")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == len(AREAS)
    names = {a["name"] for a in body}
    assert "Indiranagar" in names
    assert all(a["city"] == "Bengaluru" for a in body)


def test_list_categories(client):
    response = client.get("/categories")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == len(CATEGORIES)
    names = {c["name"] for c in body}
    assert names == set(CATEGORIES)


def test_list_price_sources(client):
    response = client.get("/price-sources")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == len(PRICE_SOURCES)
    for source in body:
        assert source["website_url"] is None, "seed sources must not have invented URLs"

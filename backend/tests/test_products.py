def test_list_products(client):
    response = client.get("/products")
    assert response.status_code == 200
    body = response.json()
    assert len(body) > 0


def test_search_products_by_name(client):
    response = client.get("/products", params={"search": "rice"})
    assert response.status_code == 200
    body = response.json()
    assert len(body) > 0
    assert all("rice" in p["name"].lower() for p in body)


def test_distinct_package_sizes_are_separate_products(client):
    response = client.get("/products", params={"search": "Sona Masoori Rice", "limit": 10})
    body = response.json()
    quantities = {(str(p["quantity"]), p["unit"]) for p in body}
    assert len(quantities) >= 3, "1kg/5kg/10kg Rice should be distinct product rows"


def test_get_product_detail(client):
    listing = client.get("/products", params={"search": "Sona Masoori Rice", "limit": 1}).json()
    product_id = listing[0]["id"]

    response = client.get(f"/products/{product_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == product_id
    assert body["category"]["name"] == "Grains"


def test_get_nonexistent_product_returns_404(client):
    response = client.get("/products/999999999")
    assert response.status_code == 404


def test_list_products_with_invalid_category_id_returns_400(client):
    response = client.get("/products", params={"category_id": 999999999})
    assert response.status_code == 400

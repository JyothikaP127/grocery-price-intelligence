def _find_product(client, search: str) -> int:
    body = client.get("/products", params={"search": search, "limit": 1}).json()
    assert body, f"expected at least one product matching {search!r}"
    return body[0]["id"]


def test_list_favorites_empty_for_new_user(client, make_user):
    user = make_user()
    response = client.get("/favorites", headers=user["headers"])
    assert response.status_code == 200
    assert response.json() == []


def test_add_favorite(client, make_user):
    user = make_user()
    product_id = _find_product(client, "Onion")

    response = client.post(f"/favorites/{product_id}", headers=user["headers"])
    assert response.status_code == 201
    body = response.json()
    assert body["product_id"] == product_id
    assert body["product"]["name"]

    listed = client.get("/favorites", headers=user["headers"]).json()
    assert len(listed) == 1
    assert listed[0]["product_id"] == product_id


def test_add_favorite_twice_is_idempotent_not_duplicated(client, make_user):
    user = make_user()
    product_id = _find_product(client, "Onion")

    client.post(f"/favorites/{product_id}", headers=user["headers"])
    second = client.post(f"/favorites/{product_id}", headers=user["headers"])
    assert second.status_code == 201

    listed = client.get("/favorites", headers=user["headers"]).json()
    assert len(listed) == 1


def test_add_favorite_invalid_product_returns_404(client, make_user):
    user = make_user()
    response = client.post("/favorites/999999999", headers=user["headers"])
    assert response.status_code == 404


def test_remove_favorite(client, make_user):
    user = make_user()
    product_id = _find_product(client, "Onion")
    client.post(f"/favorites/{product_id}", headers=user["headers"])

    response = client.delete(f"/favorites/{product_id}", headers=user["headers"])
    assert response.status_code == 204

    listed = client.get("/favorites", headers=user["headers"]).json()
    assert listed == []


def test_remove_nonexistent_favorite_is_clean_not_an_error(client, make_user):
    user = make_user()
    product_id = _find_product(client, "Onion")
    response = client.delete(f"/favorites/{product_id}", headers=user["headers"])
    assert response.status_code == 204


def test_check_favorite_endpoint(client, make_user):
    user = make_user()
    product_id = _find_product(client, "Onion")

    before = client.get(f"/favorites/{product_id}/check", headers=user["headers"]).json()
    assert before == {"product_id": product_id, "is_favorite": False}

    client.post(f"/favorites/{product_id}", headers=user["headers"])
    after = client.get(f"/favorites/{product_id}/check", headers=user["headers"]).json()
    assert after == {"product_id": product_id, "is_favorite": True}


def test_favorites_require_authentication(client):
    product_id = _find_product(client, "Onion")
    assert client.get("/favorites").status_code == 401
    assert client.post(f"/favorites/{product_id}").status_code == 401
    assert client.delete(f"/favorites/{product_id}").status_code == 401
    assert client.get(f"/favorites/{product_id}/check").status_code == 401


def test_favorites_are_strictly_user_scoped(client, make_user):
    user_a = make_user()
    user_b = make_user()
    product_id = _find_product(client, "Onion")

    client.post(f"/favorites/{product_id}", headers=user_a["headers"])

    a_list = client.get("/favorites", headers=user_a["headers"]).json()
    b_list = client.get("/favorites", headers=user_b["headers"]).json()
    assert len(a_list) == 1
    assert b_list == []

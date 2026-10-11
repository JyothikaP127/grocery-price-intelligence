def _find_product(client, search: str) -> int:
    body = client.get("/products", params={"search": search, "limit": 1}).json()
    assert body, f"expected at least one product matching {search!r}"
    return body[0]["id"]


def _create_list(client, user, name="Weekly groceries"):
    response = client.post("/shopping-lists", json={"name": name}, headers=user["headers"])
    assert response.status_code == 201, response.text
    return response.json()["id"]


# --- CRUD -------------------------------------------------------------


def test_create_list(client, make_user):
    user = make_user()
    response = client.post("/shopping-lists", json={"name": "Weekly groceries"}, headers=user["headers"])
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Weekly groceries"
    assert body["items"] == []


def test_create_list_blank_name_returns_422(client, make_user):
    user = make_user()
    response = client.post("/shopping-lists", json={"name": "   "}, headers=user["headers"])
    assert response.status_code == 422


def test_list_shopping_lists_shows_item_count(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    product_id = _find_product(client, "Onion")
    client.post(f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 2}, headers=user["headers"])

    listed = client.get("/shopping-lists", headers=user["headers"]).json()
    assert len(listed) == 1
    assert listed[0]["item_count"] == 1


def test_get_list_detail(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    response = client.get(f"/shopping-lists/{list_id}", headers=user["headers"])
    assert response.status_code == 200
    assert response.json()["id"] == list_id


def test_rename_list(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    response = client.patch(f"/shopping-lists/{list_id}", json={"name": "Renamed"}, headers=user["headers"])
    assert response.status_code == 200
    assert response.json()["name"] == "Renamed"


def test_delete_list(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    response = client.delete(f"/shopping-lists/{list_id}", headers=user["headers"])
    assert response.status_code == 204
    assert client.get(f"/shopping-lists/{list_id}", headers=user["headers"]).status_code == 404


def test_get_nonexistent_list_returns_404(client, make_user):
    user = make_user()
    response = client.get("/shopping-lists/999999999", headers=user["headers"])
    assert response.status_code == 404


# --- items --------------------------------------------------------------


def test_add_item(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    product_id = _find_product(client, "Onion")

    response = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 3}, headers=user["headers"]
    )
    assert response.status_code == 201
    body = response.json()
    assert body["product_id"] == product_id
    assert float(body["quantity"]) == 3


def test_add_item_defaults_quantity_to_one(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    product_id = _find_product(client, "Onion")

    response = client.post(f"/shopping-lists/{list_id}/items", json={"product_id": product_id}, headers=user["headers"])
    assert response.status_code == 201
    assert float(response.json()["quantity"]) == 1


def test_add_duplicate_product_to_list_returns_409(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    product_id = _find_product(client, "Onion")

    client.post(f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 1}, headers=user["headers"])
    second = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 1}, headers=user["headers"]
    )
    assert second.status_code == 409


def test_add_item_invalid_product_returns_404(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    response = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": 999999999, "quantity": 1}, headers=user["headers"]
    )
    assert response.status_code == 404


def test_add_item_invalid_quantity_returns_422(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    product_id = _find_product(client, "Onion")

    zero = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 0}, headers=user["headers"]
    )
    negative = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": -5}, headers=user["headers"]
    )
    assert zero.status_code == 422
    assert negative.status_code == 422


def test_add_item_to_nonexistent_list_returns_404(client, make_user):
    user = make_user()
    product_id = _find_product(client, "Onion")
    response = client.post(
        "/shopping-lists/999999999/items", json={"product_id": product_id, "quantity": 1}, headers=user["headers"]
    )
    assert response.status_code == 404


def test_update_item_quantity(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    product_id = _find_product(client, "Onion")
    item = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 1}, headers=user["headers"]
    ).json()

    response = client.patch(
        f"/shopping-lists/{list_id}/items/{item['id']}", json={"quantity": 7}, headers=user["headers"]
    )
    assert response.status_code == 200
    assert float(response.json()["quantity"]) == 7


def test_update_item_invalid_quantity_returns_422(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    product_id = _find_product(client, "Onion")
    item = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 1}, headers=user["headers"]
    ).json()

    response = client.patch(f"/shopping-lists/{list_id}/items/{item['id']}", json={"quantity": -1}, headers=user["headers"])
    assert response.status_code == 422


def test_delete_item(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    product_id = _find_product(client, "Onion")
    item = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 1}, headers=user["headers"]
    ).json()

    response = client.delete(f"/shopping-lists/{list_id}/items/{item['id']}", headers=user["headers"])
    assert response.status_code == 204

    detail = client.get(f"/shopping-lists/{list_id}", headers=user["headers"]).json()
    assert detail["items"] == []


def test_delete_nonexistent_item_returns_404(client, make_user):
    user = make_user()
    list_id = _create_list(client, user)
    response = client.delete(f"/shopping-lists/{list_id}/items/999999999", headers=user["headers"])
    assert response.status_code == 404


# --- authentication -------------------------------------------------------


def test_unauthenticated_access_returns_401(client):
    assert client.get("/shopping-lists").status_code == 401
    assert client.post("/shopping-lists", json={"name": "x"}).status_code == 401
    assert client.get("/shopping-lists/1").status_code == 401
    assert client.patch("/shopping-lists/1", json={"name": "x"}).status_code == 401
    assert client.delete("/shopping-lists/1").status_code == 401
    assert client.post("/shopping-lists/1/items", json={"product_id": 1}).status_code == 401
    assert client.patch("/shopping-lists/1/items/1", json={"quantity": 1}).status_code == 401
    assert client.delete("/shopping-lists/1/items/1").status_code == 401


# --- ownership / cross-user isolation -------------------------------------


def test_cannot_read_another_users_list(client, make_user):
    owner = make_user()
    intruder = make_user()
    list_id = _create_list(client, owner)

    response = client.get(f"/shopping-lists/{list_id}", headers=intruder["headers"])
    assert response.status_code == 404


def test_cannot_rename_another_users_list(client, make_user):
    owner = make_user()
    intruder = make_user()
    list_id = _create_list(client, owner)

    response = client.patch(f"/shopping-lists/{list_id}", json={"name": "Hijacked"}, headers=intruder["headers"])
    assert response.status_code == 404

    unchanged = client.get(f"/shopping-lists/{list_id}", headers=owner["headers"]).json()
    assert unchanged["name"] != "Hijacked"


def test_cannot_delete_another_users_list(client, make_user):
    owner = make_user()
    intruder = make_user()
    list_id = _create_list(client, owner)

    response = client.delete(f"/shopping-lists/{list_id}", headers=intruder["headers"])
    assert response.status_code == 404
    assert client.get(f"/shopping-lists/{list_id}", headers=owner["headers"]).status_code == 200


def test_cannot_add_item_to_another_users_list(client, make_user):
    owner = make_user()
    intruder = make_user()
    list_id = _create_list(client, owner)
    product_id = _find_product(client, "Onion")

    response = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 1}, headers=intruder["headers"]
    )
    assert response.status_code == 404


def test_cannot_modify_item_in_another_users_list(client, make_user):
    owner = make_user()
    intruder = make_user()
    list_id = _create_list(client, owner)
    product_id = _find_product(client, "Onion")
    item = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 1}, headers=owner["headers"]
    ).json()

    response = client.patch(
        f"/shopping-lists/{list_id}/items/{item['id']}", json={"quantity": 99}, headers=intruder["headers"]
    )
    assert response.status_code == 404

    unchanged = client.get(f"/shopping-lists/{list_id}", headers=owner["headers"]).json()
    assert float(unchanged["items"][0]["quantity"]) == 1


def test_cannot_delete_item_in_another_users_list(client, make_user):
    owner = make_user()
    intruder = make_user()
    list_id = _create_list(client, owner)
    product_id = _find_product(client, "Onion")
    item = client.post(
        f"/shopping-lists/{list_id}/items", json={"product_id": product_id, "quantity": 1}, headers=owner["headers"]
    ).json()

    response = client.delete(f"/shopping-lists/{list_id}/items/{item['id']}", headers=intruder["headers"])
    assert response.status_code == 404

    unchanged = client.get(f"/shopping-lists/{list_id}", headers=owner["headers"]).json()
    assert len(unchanged["items"]) == 1

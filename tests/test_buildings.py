URL = "/api/v1/buildings"


def test_create_list_get(client, building):
    assert client.get(URL).get_json()["data"] == [building]
    assert client.get(f"{URL}/{building['id']}").get_json()["data"]["code"] == "SCI"


def test_update(client, building):
    response = client.put(f"{URL}/{building['id']}", json={"name": "Labs"})
    assert response.status_code == 200
    assert response.get_json()["data"]["name"] == "Labs"


def test_duplicate_code(client, building):
    body = {"name": "Other", "code": "sci", "location": "South"}
    assert client.post(URL, json=body).status_code == 409
    other = client.post(URL, json={**body, "code": "ART"}).get_json()["data"]
    assert client.put(f"{URL}/{other['id']}", json={"code": "SCI"}).status_code == 409


def test_invalid_input(client, building):
    assert client.post(URL, json={"name": " "}).status_code == 400
    assert client.post(URL, data="not json").status_code == 400
    assert client.put(f"{URL}/{building['id']}", json={}).status_code == 400
    assert client.put(f"{URL}/{building['id']}", json={"id": 9}).status_code == 400


def test_nonexistent(client):
    assert client.get(f"{URL}/999").status_code == 404
    assert client.put(f"{URL}/999", json={"name": "x"}).status_code == 404
    assert client.delete(f"{URL}/999").status_code == 404
    assert client.get(f"{URL}/99999999999999999999").status_code == 404


def test_delete(client, building, make_room):
    room = make_room()
    assert client.delete(f"{URL}/{building['id']}").status_code == 409
    assert client.delete(f"/api/v1/rooms/{room['id']}").status_code == 204
    assert client.delete(f"{URL}/{building['id']}").status_code == 204

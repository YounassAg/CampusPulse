import pytest

URL = "/api/v1/rooms"


def test_create_and_get(client, make_room):
    room = make_room()
    assert room["status"] == "available"
    assert client.get(f"{URL}/{room['id']}").get_json()["data"]["name"] == "B204"


@pytest.mark.parametrize("capacity", [0, -1, "40", 2.5, True, 10**12])
def test_invalid_capacity(client, building, capacity):
    body = {"building_id": building["id"], "name": "X", "capacity": capacity,
            "room_type": "classroom"}
    assert client.post(URL, json=body).status_code == 400


def test_unknown_building_and_duplicate_name(client, building, make_room):
    body = {"building_id": 999, "name": "X", "capacity": 5, "room_type": "classroom"}
    assert client.post(URL, json=body).status_code == 400
    make_room()
    body = {**body, "building_id": building["id"], "name": "B204"}
    assert client.post(URL, json=body).status_code == 409


def test_filters_and_available(client, building, make_room):
    make_room("A", 20)
    make_room("B", 100, room_type="auditorium")
    make_room("C", 50, status="maintenance")

    def names(query):
        return [r["name"] for r in client.get(URL + query).get_json()["data"]]

    assert names("?room_type=auditorium") == ["B"]
    assert names("?status=maintenance") == ["C"]
    assert names(f"?building_id={building['id']}&min_capacity=50") == ["B", "C"]
    assert names("/available") == ["A", "B"]
    assert names("/available?min_capacity=30") == ["B"]
    assert client.get(URL + "?min_capacity=abc").status_code == 400
    assert client.get(URL + "?status=closed").status_code == 400


def test_update_keeps_status_and_capacity_consistent(client, make_room, record):
    room = make_room(capacity=10)
    url = f"{URL}/{room['id']}"
    record(room["id"], 5)
    assert client.put(url, json={"status": "available"}).status_code == 409
    assert client.put(url, json={"capacity": 4}).status_code == 409
    client.put(url, json={"status": "maintenance"})
    # Leaving maintenance follows the latest measurement.
    response = client.put(url, json={"status": "available"})
    assert response.get_json()["data"]["status"] == "occupied"


def test_delete_room_removes_history(client, make_room, record):
    room = make_room()
    record(room["id"], 40)
    assert client.delete(f"{URL}/{room['id']}").status_code == 204
    assert client.get(f"{URL}/{room['id']}").status_code == 404
    assert client.get("/api/v1/alerts").get_json()["data"] == []

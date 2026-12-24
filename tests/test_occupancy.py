import pytest

URL = "/api/v1/occupancy"


def test_record_and_utilization(client, make_room, record):
    room = make_room(capacity=30)
    response = record(room["id"], 10)
    assert response.status_code == 201
    assert response.get_json()["data"]["utilization"] == 33.33
    for url in (f"{URL}/room/{room['id']}", f"/api/v1/rooms/{room['id']}/occupancy"):
        assert client.get(url).get_json()["data"]["current_occupancy"] == 10


@pytest.mark.parametrize("count", [-1, 41, "3", None])
def test_rejects_invalid(client, make_room, record, count):
    room = make_room()
    assert record(room["id"], count).status_code == 400
    assert client.get(f"{URL}/room/{room['id']}/history").get_json()["data"] == []


def test_unknown_room(client, record):
    assert record(999, 1).status_code == 404
    assert client.get(f"{URL}/room/999").status_code == 404
    assert client.get(f"{URL}/room/999/history").status_code == 404


def test_history_and_all_rooms(client, make_room, record):
    first, second = make_room("A"), make_room("B")
    for count in (1, 2, 3):
        record(first["id"], count)
    history = client.get(f"{URL}/room/{first['id']}/history").get_json()["data"]
    assert [h["current_occupancy"] for h in history] == [3, 2, 1]
    page = client.get(f"{URL}/room/{first['id']}/history?limit=1&offset=1").get_json()["data"]
    assert page[0]["current_occupancy"] == 2
    current = client.get(URL).get_json()["data"]
    assert [c["current_occupancy"] for c in current] == [3, None]
    empty = client.get(f"{URL}/room/{second['id']}").get_json()
    assert empty["data"] is None


def test_status_updates(client, make_room, record):
    room = make_room()

    def status():
        return client.get(f"/api/v1/rooms/{room['id']}").get_json()["data"]["status"]

    record(room["id"], 3)
    assert status() == "occupied"
    record(room["id"], 0)
    assert status() == "available"
    client.put(f"/api/v1/rooms/{room['id']}", json={"status": "maintenance"})
    record(room["id"], 0)
    assert status() == "maintenance"

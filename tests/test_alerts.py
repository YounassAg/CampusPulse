import pytest
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Alert

URL = "/api/v1/alerts"


def types(client, path=""):
    return sorted(a["alert_type"] for a in client.get(URL + path).get_json()["data"])


@pytest.mark.parametrize("count, expected", [
    (31, []),
    (32, ["NEAR_CAPACITY"]),
    (40, ["FULL_CAPACITY", "NEAR_CAPACITY"]),
])
def test_thresholds(client, make_room, record, count, expected):
    record(make_room()["id"], count)
    assert types(client) == expected


def test_no_duplicates_then_resolve(client, make_room, record):
    room = make_room()
    record(room["id"], 35)
    record(room["id"], 36)
    [alert] = client.get(f"{URL}/room/{room['id']}").get_json()["data"]
    response = client.patch(f"{URL}/{alert['id']}/resolve")
    assert response.get_json()["data"]["is_resolved"] is True
    assert types(client, "/unresolved") == []
    assert client.patch(f"{URL}/{alert['id']}/resolve").status_code == 409
    record(room["id"], 37)  # the condition can alert again once resolved
    assert types(client) == ["NEAR_CAPACITY", "NEAR_CAPACITY"]


def test_maintenance_alert(client, make_room):
    room = make_room()
    for _ in range(2):
        client.put(f"/api/v1/rooms/{room['id']}", json={"status": "maintenance"})
    assert types(client) == ["MAINTENANCE"]


def test_capacity_reduction_raises_alert(client, make_room, record):
    room = make_room()
    record(room["id"], 20)
    client.put(f"/api/v1/rooms/{room['id']}", json={"capacity": 20})
    assert types(client) == ["FULL_CAPACITY", "NEAR_CAPACITY"]


def test_database_blocks_duplicate_active_alert(make_room):
    room_id = make_room()["id"]
    for _ in range(2):
        db.session.add(Alert(room_id=room_id, alert_type="MAINTENANCE", severity="INFO", message="m"))
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_unknown_ids(client):
    assert client.patch(f"{URL}/999/resolve").status_code == 404
    assert client.get(f"{URL}/room/999").status_code == 404

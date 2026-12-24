from flask import Blueprint
from sqlalchemy import select

from ..extensions import db
from ..models import ROOM_STATUSES, ROOM_TYPES, Building, Room
from ..schemas.room_schema import RoomSchema
from ..services import alert_service, occupancy_service
from ..utils.helpers import choice_arg, get_or_404, int_arg, load_json
from ..utils.responses import ApiError, success

bp = Blueprint("rooms", __name__)


def filtered_rooms(status=None):
    query = select(Room).order_by(Room.id)
    building_id = int_arg("building_id")
    room_type = choice_arg("room_type", ROOM_TYPES)
    requested_status = choice_arg("status", ROOM_STATUSES)
    min_capacity = int_arg("min_capacity")
    if building_id:
        query = query.where(Room.building_id == building_id)
    if room_type:
        query = query.where(Room.room_type == room_type)
    if status or requested_status:
        query = query.where(Room.status == (status or requested_status))
    if min_capacity:
        query = query.where(Room.capacity >= min_capacity)
    return [room.to_dict() for room in db.session.scalars(query)]


def check_references(building_id, name, ignore_id=None):
    if db.session.get(Building, building_id) is None:
        raise ApiError("Building does not exist", 400, {"building_id": ["Unknown building."]})
    other = db.session.scalar(select(Room.id).filter_by(building_id=building_id, name=name))
    if other and other != ignore_id:
        raise ApiError(
            "Room name already exists in this building", 409, {"name": ["Must be unique."]}
        )


@bp.post("")
def create():
    data = load_json(RoomSchema())
    check_references(data["building_id"], data["name"])
    room = Room(**data)
    db.session.add(room)
    db.session.flush()
    alert_service.check_maintenance(room)
    db.session.commit()
    return success(room.to_dict(), "Room created successfully", 201)


@bp.get("")
def index():
    return success(filtered_rooms())


@bp.get("/available")
def available():
    return success(filtered_rooms(status="available"))


@bp.get("/<int(max=2147483647):room_id>")
def show(room_id):
    return success(get_or_404(Room, room_id).to_dict())


@bp.put("/<int(max=2147483647):room_id>")
def update(room_id):
    room = get_or_404(Room, room_id, for_update=True)
    data = load_json(RoomSchema(), partial=True)
    check_references(
        data.get("building_id", room.building_id), data.get("name", room.name), room.id
    )
    latest = occupancy_service.latest_for(room.id)
    count = latest.current_occupancy if latest else None

    capacity = data.get("capacity", room.capacity)
    if count is not None and capacity < count:
        raise ApiError(
            "Capacity is below the current occupancy", 409,
            {"capacity": [f"Latest measurement is {count}."]},
        )

    new_status = data.get("status")
    if count is not None and new_status in ("available", "occupied"):
        expected = occupancy_service.status_for(count)
        if room.status == "maintenance":
            data["status"] = expected  # leaving maintenance: follow the latest measurement
        elif new_status != expected:
            raise ApiError(
                "Status contradicts the latest occupancy", 409,
                {"status": [f"Latest measurement is {count}."]},
            )

    for key, value in data.items():
        setattr(room, key, value)
    alert_service.check_maintenance(room)
    if "capacity" in data and count is not None:
        alert_service.check_capacity(room, count)
    db.session.commit()
    return success(room.to_dict(), "Room updated successfully")


@bp.delete("/<int(max=2147483647):room_id>")
def delete(room_id):
    db.session.delete(get_or_404(Room, room_id))
    db.session.commit()
    return "", 204


@bp.get("/<int(max=2147483647):room_id>/occupancy")
def latest_occupancy(room_id):
    get_or_404(Room, room_id)
    latest = occupancy_service.latest_for(room_id)
    message = "OK" if latest else "No occupancy recorded yet"
    return success(latest.to_dict() if latest else None, message)

from flask import Blueprint
from sqlalchemy import select

from ..extensions import db
from ..models import Occupancy, Room
from ..schemas.occupancy_schema import OccupancySchema
from ..services import occupancy_service
from ..utils.helpers import get_or_404, int_arg, load_json
from ..utils.responses import success
from .rooms import latest_occupancy

bp = Blueprint("occupancy", __name__)


@bp.post("")
def create():
    data = load_json(OccupancySchema())
    measurement = occupancy_service.record(data["room_id"], data["current_occupancy"])
    return success(measurement.to_dict(), "Occupancy recorded successfully", 201)


@bp.get("")
def index():
    latest = occupancy_service.latest_by_room()
    result = []
    for room in db.session.scalars(select(Room).order_by(Room.id)):
        record = latest.get(room.id)
        data = record.to_dict() if record else {
            "room_id": room.id, "current_occupancy": None, "capacity": room.capacity,
            "utilization": None, "recorded_at": None,
        }
        result.append({**data, "room_name": room.name, "status": room.status})
    return success(result)


bp.add_url_rule("/room/<int(max=2147483647):room_id>", view_func=latest_occupancy)


@bp.get("/room/<int(max=2147483647):room_id>/history")
def history(room_id):
    """Newest first. Optional ?limit= and ?offset=."""
    get_or_404(Room, room_id)
    query = select(Occupancy).filter_by(room_id=room_id).order_by(*occupancy_service.NEWEST_FIRST)
    query = query.limit(int_arg("limit", default=100)).offset(int_arg("offset", 0, 0))
    return success([record.to_dict() for record in db.session.scalars(query)])

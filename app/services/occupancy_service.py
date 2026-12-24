from sqlalchemy import func, select

from ..extensions import db
from ..models import Occupancy, Room
from ..utils.helpers import get_or_404
from ..utils.responses import ApiError
from . import alert_service

NEWEST_FIRST = (Occupancy.recorded_at.desc(), Occupancy.id.desc())


def latest_for(room_id):
    return db.session.scalar(
        select(Occupancy).filter_by(room_id=room_id).order_by(*NEWEST_FIRST).limit(1)
    )


def latest_by_room():
    """Map room_id to its latest record, using one query."""
    rank = func.row_number().over(partition_by=Occupancy.room_id, order_by=NEWEST_FIRST)
    ranked = select(Occupancy.id, rank.label("rank")).subquery()
    query = select(Occupancy).join(ranked, ranked.c.id == Occupancy.id).where(ranked.c.rank == 1)
    return {record.room_id: record for record in db.session.scalars(query)}


def status_for(count):
    return "occupied" if count > 0 else "available"


def record(room_id, count):
    # Row lock (PostgreSQL) serializes concurrent measurements of one room.
    room = get_or_404(Room, room_id, for_update=True)
    if count > room.capacity:
        raise ApiError(
            "Room capacity exceeded", 400,
            {"current_occupancy": ["Occupancy cannot exceed room capacity."]},
        )
    measurement = Occupancy(room=room, current_occupancy=count)
    db.session.add(measurement)
    if room.status != "maintenance":
        room.status = status_for(count)
    alert_service.check_capacity(room, count)
    db.session.commit()
    return measurement

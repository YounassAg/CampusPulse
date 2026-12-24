from ..extensions import db
from ..utils.helpers import iso, utcnow

ROOM_TYPES = ("classroom", "laboratory", "meeting_room", "auditorium")
ROOM_STATUSES = ("available", "occupied", "maintenance")


def _in(column, values):
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


class Room(db.Model):
    __tablename__ = "rooms"
    __table_args__ = (
        db.UniqueConstraint("building_id", "name", name="uq_rooms_building_name"),
        db.CheckConstraint("capacity > 0", name="capacity_positive"),
        db.CheckConstraint(_in("room_type", ROOM_TYPES), name="room_type_valid"),
        db.CheckConstraint(_in("status", ROOM_STATUSES), name="status_valid"),
    )

    id = db.Column(db.Integer, primary_key=True)
    building_id = db.Column(
        db.Integer, db.ForeignKey("buildings.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name = db.Column(db.String(80), nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    room_type = db.Column(db.String(20), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, default="available", index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    building = db.relationship("Building", back_populates="rooms")
    occupancies = db.relationship("Occupancy", back_populates="room", cascade="all, delete-orphan")
    alerts = db.relationship("Alert", back_populates="room", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "building_id": self.building_id,
            "name": self.name,
            "capacity": self.capacity,
            "room_type": self.room_type,
            "status": self.status,
            "created_at": iso(self.created_at),
        }

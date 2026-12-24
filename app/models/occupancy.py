from ..extensions import db
from ..utils.helpers import iso, utcnow


class Occupancy(db.Model):
    __tablename__ = "occupancy_records"
    __table_args__ = (
        db.CheckConstraint("current_occupancy >= 0", name="occupancy_not_negative"),
        db.Index("ix_occupancy_records_room_recorded", "room_id", "recorded_at"),
    )

    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(db.Integer, db.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False)
    current_occupancy = db.Column(db.Integer, nullable=False)
    recorded_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    room = db.relationship("Room", back_populates="occupancies")

    def to_dict(self):
        # Utilization is computed against the room's capacity as it is now.
        return {
            "id": self.id,
            "room_id": self.room_id,
            "current_occupancy": self.current_occupancy,
            "capacity": self.room.capacity,
            "utilization": round(self.current_occupancy / self.room.capacity * 100, 2),
            "recorded_at": iso(self.recorded_at),
        }

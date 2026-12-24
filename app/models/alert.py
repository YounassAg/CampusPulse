from ..extensions import db
from ..utils.helpers import iso, utcnow

ALERT_TYPES = ("NEAR_CAPACITY", "FULL_CAPACITY", "MAINTENANCE")


class Alert(db.Model):
    __tablename__ = "alerts"
    __table_args__ = (
        db.CheckConstraint(
            "alert_type IN ('NEAR_CAPACITY', 'FULL_CAPACITY', 'MAINTENANCE')", name="type_valid"
        ),
        db.CheckConstraint("severity IN ('INFO', 'WARNING', 'CRITICAL')", name="severity_valid"),
        # At most one unresolved alert per room and type, even under concurrency.
        db.Index(
            "uq_alerts_active_room_type",
            "room_id",
            "alert_type",
            unique=True,
            sqlite_where=db.text("is_resolved = 0"),
            postgresql_where=db.text("is_resolved = false"),
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    room_id = db.Column(
        db.Integer, db.ForeignKey("rooms.id", ondelete="CASCADE"), nullable=False, index=True
    )
    alert_type = db.Column(db.String(20), nullable=False)
    message = db.Column(db.String(255), nullable=False)
    severity = db.Column(db.String(10), nullable=False)
    is_resolved = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    room = db.relationship("Room", back_populates="alerts")

    def to_dict(self):
        return {
            "id": self.id,
            "room_id": self.room_id,
            "alert_type": self.alert_type,
            "message": self.message,
            "severity": self.severity,
            "is_resolved": self.is_resolved,
            "created_at": iso(self.created_at),
        }

import logging

from sqlalchemy import select

from ..extensions import db
from ..models import Alert

logger = logging.getLogger(__name__)

NEAR_CAPACITY_PERCENT = 80


def raise_alert(room, alert_type, severity, message):
    """Add an alert unless an unresolved one of this type already exists for the room."""
    existing = db.session.scalar(
        select(Alert.id).filter_by(room_id=room.id, alert_type=alert_type, is_resolved=False)
    )
    if existing:
        return None
    alert = Alert(room=room, alert_type=alert_type, severity=severity, message=message)
    db.session.add(alert)
    logger.info("Alert %s for room %s", alert_type, room.id)
    return alert


def check_capacity(room, count):
    alerts = []
    # Integer comparison avoids floating point errors at the threshold.
    if count * 100 >= room.capacity * NEAR_CAPACITY_PERCENT:
        alerts.append(raise_alert(
            room, "NEAR_CAPACITY", "WARNING",
            f"Room {room.name} is at {count}/{room.capacity} occupants.",
        ))
    if count >= room.capacity:
        alerts.append(raise_alert(
            room, "FULL_CAPACITY", "CRITICAL", f"Room {room.name} is full ({count}/{room.capacity}).",
        ))
    return [a for a in alerts if a]


def check_maintenance(room):
    if room.status == "maintenance":
        raise_alert(room, "MAINTENANCE", "INFO", f"Room {room.name} is under maintenance.")

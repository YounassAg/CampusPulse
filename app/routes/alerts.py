from flask import Blueprint
from sqlalchemy import select

from ..extensions import db
from ..models import Alert, Room
from ..utils.helpers import get_or_404
from ..utils.responses import ApiError, success

bp = Blueprint("alerts", __name__)


def listing(**filters):
    query = select(Alert).filter_by(**filters).order_by(Alert.id.desc())
    return success([alert.to_dict() for alert in db.session.scalars(query)])


@bp.get("")
def index():
    return listing()


@bp.get("/unresolved")
def unresolved():
    return listing(is_resolved=False)


@bp.get("/room/<int(max=2147483647):room_id>")
def for_room(room_id):
    get_or_404(Room, room_id)
    return listing(room_id=room_id)


@bp.patch("/<int(max=2147483647):alert_id>/resolve")
def resolve(alert_id):
    alert = get_or_404(Alert, alert_id)
    if alert.is_resolved:
        raise ApiError("Alert is already resolved", 409)
    alert.is_resolved = True
    db.session.commit()
    return success(alert.to_dict(), "Alert resolved successfully")

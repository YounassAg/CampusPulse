from flask import Blueprint
from sqlalchemy import select

from ..extensions import db
from ..models import Building, Room
from ..schemas.building_schema import BuildingSchema
from ..utils.helpers import get_or_404, load_json
from ..utils.responses import ApiError, success

bp = Blueprint("buildings", __name__)


def ensure_code_free(code, ignore_id=None):
    other = db.session.scalar(select(Building.id).filter_by(code=code))
    if other and other != ignore_id:
        raise ApiError("Building code already exists", 409, {"code": ["Must be unique."]})


@bp.post("")
def create():
    data = load_json(BuildingSchema())
    ensure_code_free(data["code"])
    building = Building(**data)
    db.session.add(building)
    db.session.commit()
    return success(building.to_dict(), "Building created successfully", 201)


@bp.get("")
def index():
    buildings = db.session.scalars(select(Building).order_by(Building.id))
    return success([b.to_dict() for b in buildings])


@bp.get("/<int(max=2147483647):building_id>")
def show(building_id):
    return success(get_or_404(Building, building_id).to_dict())


@bp.put("/<int(max=2147483647):building_id>")
def update(building_id):
    building = get_or_404(Building, building_id)
    data = load_json(BuildingSchema(), partial=True)
    if "code" in data:
        ensure_code_free(data["code"], building.id)
    for key, value in data.items():
        setattr(building, key, value)
    db.session.commit()
    return success(building.to_dict(), "Building updated successfully")


@bp.delete("/<int(max=2147483647):building_id>")
def delete(building_id):
    building = get_or_404(Building, building_id)
    if db.session.scalar(select(Room.id).filter_by(building_id=building.id).limit(1)):
        raise ApiError("Cannot delete a building that has rooms", 409)
    db.session.delete(building)
    db.session.commit()
    return "", 204

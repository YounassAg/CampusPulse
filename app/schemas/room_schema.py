from marshmallow import Schema, fields, validate

from ..models import ROOM_STATUSES, ROOM_TYPES
from .fields import Integer, Text, id_field


class RoomSchema(Schema):
    building_id = id_field()
    name = Text(80, required=True)
    capacity = Integer(
        required=True,
        validate=validate.Range(min=1, max=100_000, error="Capacity must be between 1 and 100000."),
    )
    room_type = fields.String(required=True, validate=validate.OneOf(ROOM_TYPES))
    status = fields.String(validate=validate.OneOf(ROOM_STATUSES))

from marshmallow import Schema, validate

from .fields import Integer, id_field


class OccupancySchema(Schema):
    room_id = id_field()
    current_occupancy = Integer(
        required=True,
        validate=validate.Range(min=0, max=100_000, error="Occupancy must be between 0 and 100000."),
    )

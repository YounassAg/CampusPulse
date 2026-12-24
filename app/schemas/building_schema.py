from marshmallow import Schema, fields, post_load, validate

from .fields import Text


class BuildingSchema(Schema):
    name = Text(120, required=True)
    code = Text(20, required=True)
    location = Text(200, required=True)
    description = fields.String(allow_none=True, validate=validate.Length(max=1000))

    @post_load
    def normalize(self, data, **kwargs):
        if "code" in data:
            data["code"] = data["code"].upper()
        return data

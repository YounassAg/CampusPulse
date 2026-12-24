from marshmallow import fields, validate

from ..utils.helpers import MAX_ID


class Integer(fields.Integer):
    """Accept real JSON integers only: no strings, floats or booleans."""

    def __init__(self, **kwargs):
        super().__init__(strict=True, **kwargs)

    def _deserialize(self, value, attr, data, **kwargs):
        if isinstance(value, bool):
            raise self.make_error("invalid", input=value)
        return super()._deserialize(value, attr, data, **kwargs)


def id_field():
    return Integer(required=True, validate=validate.Range(min=1, max=MAX_ID))


class Text(fields.String):
    """String with surrounding whitespace removed and blank values rejected."""

    def __init__(self, max_length, **kwargs):
        super().__init__(validate=validate.Length(min=1, max=max_length), **kwargs)

    def _deserialize(self, value, attr, data, **kwargs):
        return super()._deserialize(value, attr, data, **kwargs).strip()

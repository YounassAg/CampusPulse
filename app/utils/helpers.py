from datetime import datetime, timezone

from flask import request

from ..extensions import db
from .responses import ApiError

MAX_ID = 2_147_483_647


def utcnow():
    return datetime.now(timezone.utc)


def iso(value):
    # SQLite drops the timezone; every stored timestamp is UTC.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def get_or_404(model, ident, for_update=False):
    obj = db.session.get(model, ident, with_for_update=for_update or None)
    if obj is None:
        raise ApiError(f"{model.__name__} not found", 404)
    return obj


def load_json(schema, partial=False):
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError("Request body must be a JSON object", 400)
    data = schema.load(body, partial=partial)
    if partial and not data:
        raise ApiError("No fields to update", 400)
    return data


def int_arg(name, minimum=1, default=None):
    raw = request.args.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError:
        value = None
    if value is None or not minimum <= value <= MAX_ID:
        raise ApiError("Invalid query parameter", 400, {name: [f"Must be an integer >= {minimum}."]})
    return value


def choice_arg(name, choices):
    value = request.args.get(name)
    if value is not None and value not in choices:
        raise ApiError("Invalid query parameter", 400, {name: [f"Must be one of: {', '.join(choices)}."]})
    return value

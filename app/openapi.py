"""OpenAPI 3 description of the API. A test checks it lists every route."""
from .models import ROOM_STATUSES, ROOM_TYPES

INT = {"type": "integer"}
STR = {"type": "string"}


def obj(required, **properties):
    return {"type": "object", "required": required, "properties": properties}


SCHEMAS = {
    "Building": obj(["name", "code", "location"], name=STR, code=STR, location=STR,
                    description={"type": "string", "nullable": True}),
    "Room": obj(["building_id", "name", "capacity", "room_type"], building_id=INT, name=STR,
                capacity={"type": "integer", "minimum": 1},
                room_type={"type": "string", "enum": list(ROOM_TYPES)},
                status={"type": "string", "enum": list(ROOM_STATUSES)}),
    "Occupancy": obj(["room_id", "current_occupancy"], room_id=INT,
                     current_occupancy={"type": "integer", "minimum": 0}),
}
ROOM_FILTERS = ("building_id", "room_type", "status", "min_capacity")


def op(tag, summary, status=200, body=None, query=(), errors=(), partial=False):
    responses = {str(status): {"description": "Success"}}
    for code in errors:
        responses[str(code)] = {"description": {400: "Invalid input", 404: "Not found",
                                                409: "Conflict", 503: "Database unavailable"}[code]}
    result = {"tags": [tag], "summary": summary, "responses": responses}
    if body:
        schema = {"$ref": f"#/components/schemas/{body}"}
        if partial:  # updates accept any subset of fields
            schema = {"type": "object", "properties": SCHEMAS[body]["properties"]}
        result["requestBody"] = {"required": True, "content": {"application/json": {"schema": schema}}}
    if query:
        result["parameters"] = [
            {"name": n, "in": "query",
             "schema": SCHEMAS["Room"]["properties"].get(n, INT) if n in ROOM_FILTERS else INT}
            for n in query
        ]
    return result


def build_spec():
    paths = {"/health": {"get": op("Health", "Health check", errors=(503,))}}
    for tag, base, name in (("Buildings", "/api/v1/buildings", "Building"),
                            ("Rooms", "/api/v1/rooms", "Room")):
        paths[base] = {
            "get": op(tag, f"List {tag.lower()}", query=ROOM_FILTERS if name == "Room" else ()),
            "post": op(tag, f"Create a {name.lower()}", 201, name, errors=(400, 409)),
        }
        paths[base + "/{id}"] = {
            "get": op(tag, f"Get a {name.lower()}", errors=(404,)),
            "put": op(tag, f"Update a {name.lower()}", body=name, errors=(400, 404, 409), partial=True),
            "delete": op(tag, f"Delete a {name.lower()}", 204, errors=(404, 409)),
        }
    paths.update({
        "/api/v1/rooms/available": {"get": op("Rooms", "Available rooms", query=ROOM_FILTERS)},
        "/api/v1/rooms/{id}/occupancy": {"get": op("Rooms", "Latest occupancy", errors=(404,))},
        "/api/v1/occupancy": {
            "get": op("Occupancy", "Current occupancy of all rooms"),
            "post": op("Occupancy", "Record a measurement", 201, "Occupancy", errors=(400, 404)),
        },
        "/api/v1/occupancy/room/{id}": {"get": op("Occupancy", "Latest occupancy", errors=(404,))},
        "/api/v1/occupancy/room/{id}/history": {
            "get": op("Occupancy", "History, newest first (limit defaults to 100)",
                      query=("limit", "offset"), errors=(400, 404))},
        "/api/v1/alerts": {"get": op("Alerts", "All alerts")},
        "/api/v1/alerts/unresolved": {"get": op("Alerts", "Unresolved alerts")},
        "/api/v1/alerts/room/{id}": {"get": op("Alerts", "Alerts of a room", errors=(404,))},
        "/api/v1/alerts/{id}/resolve": {"patch": op("Alerts", "Resolve an alert", errors=(404, 409))},
    })
    for path, operations in paths.items():
        if "{id}" in path:
            for operation in operations.values():
                operation.setdefault("parameters", []).append(
                    {"name": "id", "in": "path", "required": True, "schema": INT})
    return {
        "openapi": "3.0.3",
        "info": {"title": "CampusPulse API", "version": "1.0.0"},
        "paths": paths,
        "components": {"schemas": SCHEMAS},
    }

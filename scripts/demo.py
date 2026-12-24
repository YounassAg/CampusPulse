"""Run the main workflow against a running server: python scripts/demo.py [base_url]"""
import json
import sys
import time
import urllib.error
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5000").rstrip("/")


def call(title, method, path, body=None):
    request = urllib.request.Request(
        BASE + path,
        method=method,
        data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.load(response)
            status = response.status
    except urllib.error.HTTPError as error:
        sys.exit(f"{title} failed: {error.code} {error.read().decode()}")
    print(f"\n== {title}: {method} {path} -> {status}")
    print(json.dumps(payload["data"], indent=2))
    return payload["data"]


suffix = str(int(time.time()))[-6:]  # lets the demo run more than once
building = call("1. Create building", "POST", "/api/v1/buildings",
                {"name": "Science Block", "code": f"SCI{suffix}", "location": "North campus"})
rooms = [
    call("2. Add room", "POST", "/api/v1/rooms",
         {"building_id": building["id"], "name": name, "capacity": capacity, "room_type": kind})
    for name, capacity, kind in (("B204", 40, "classroom"), ("LAB1", 24, "laboratory"))
]
room_id = rooms[0]["id"]
call("3. Record occupancy", "POST", "/api/v1/occupancy", {"room_id": room_id, "current_occupancy": 10})
call("4. Trigger near capacity", "POST", "/api/v1/occupancy",
     {"room_id": room_id, "current_occupancy": 34})
alerts = call("5. Retrieve alert", "GET", f"/api/v1/alerts/room/{room_id}")
call("6. Resolve alert", "PATCH", f"/api/v1/alerts/{alerts[0]['id']}/resolve")
call("7. Occupancy history", "GET", f"/api/v1/occupancy/room/{room_id}/history")

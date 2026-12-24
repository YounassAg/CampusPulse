# CampusPulse

Smart university campus management REST API: buildings, rooms, occupancy tracking and automatic alerts.

## Stack
Python 3.11+, Flask, Flask-SQLAlchemy, Flask-Migrate, Marshmallow, PostgreSQL (production), SQLite (development and tests), Pytest, Gunicorn.

## Prerequisites
Python 3.11 or newer, pip, and PostgreSQL for production.

## Installation
```bash
git clone https://github.com/YounassAg/CampusPulse.git
cd CampusPulse
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt   # production: requirements.txt
cp .env.example .env
```

## Environment variables
| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | `production` makes `DATABASE_URL` mandatory |
| `DATABASE_URL` | SQLite in `instance/` | e.g. `postgresql://user:password@host:5432/dbname` |
| `HOST` | `0.0.0.0` | Listen address |
| `PORT` | `5000` | Listen port |
| `LOG_LEVEL` | `INFO` | Log level (logs go to stdout) |
| `WEB_CONCURRENCY` | `2` | Gunicorn workers |

## Database and migrations
```bash
flask --app run db upgrade                     # create or update the schema
flask --app run db migrate -m "description"    # after changing a model; review the file
flask --app run db downgrade                   # revert one revision
```

## Running
```bash
python run.py                          # development
gunicorn -c gunicorn.conf.py run:app   # production (Linux/macOS)
```

## Tests
```bash
pytest
pytest --cov=app --cov-report=term-missing
TEST_DATABASE_URL=postgresql+psycopg://user:password@localhost/campus_test pytest
```
Use a disposable database for `TEST_DATABASE_URL`: the tests drop all tables.

## API
Browsable documentation: `/docs` (Swagger UI, loaded from a CDN). Raw specification: `/openapi.json`.

| Method and path | Description |
|---|---|
| `GET /health` | Health check (503 if the database is unreachable) |
| `POST, GET /api/v1/buildings` | Create, list |
| `GET, PUT, DELETE /api/v1/buildings/{id}` | Read, update, delete (only without rooms) |
| `POST, GET /api/v1/rooms` | Create, list |
| `GET, PUT, DELETE /api/v1/rooms/{id}` | Read, update, delete |
| `GET /api/v1/rooms/available` | Available rooms |
| `GET /api/v1/rooms/{id}/occupancy` | Latest occupancy |
| `POST, GET /api/v1/occupancy` | Record, current occupancy of all rooms |
| `GET /api/v1/occupancy/room/{room_id}` | Latest occupancy |
| `GET /api/v1/occupancy/room/{room_id}/history` | History, newest first (`limit`, default 100; `offset`) |
| `GET /api/v1/alerts` | All alerts |
| `GET /api/v1/alerts/unresolved` | Unresolved alerts |
| `GET /api/v1/alerts/room/{room_id}` | Alerts of a room |
| `PATCH /api/v1/alerts/{id}/resolve` | Resolve |

Room filters (list and available): `building_id`, `room_type` (`classroom`, `laboratory`, `meeting_room`, `auditorium`), `status` (`available`, `occupied`, `maintenance`), `min_capacity`.

## Examples
```bash
curl -X POST localhost:5000/api/v1/buildings -H 'Content-Type: application/json' \
  -d '{"name":"Science Block","code":"SCI","location":"North campus"}'

curl -X POST localhost:5000/api/v1/rooms -H 'Content-Type: application/json' \
  -d '{"building_id":1,"name":"B204","capacity":40,"room_type":"classroom"}'

curl -X POST localhost:5000/api/v1/occupancy -H 'Content-Type: application/json' \
  -d '{"room_id":1,"current_occupancy":34}'
```
Response (201):
```json
{"success": true, "message": "Occupancy recorded successfully",
 "data": {"id": 1, "room_id": 1, "current_occupancy": 34, "capacity": 40,
          "utilization": 85.0, "recorded_at": "2026-12-24T10:00:00Z"}}
```
Error (400):
```json
{"success": false, "message": "Room capacity exceeded",
 "errors": {"current_occupancy": ["Occupancy cannot exceed room capacity."]}}
```
Full workflow against a running server (writes demo data): `python scripts/demo.py`

## Behaviour notes
- A measurement sets the room to `occupied` (more than 0) or `available` (0). Maintenance rooms keep their status.
- At 80% a `NEAR_CAPACITY` (WARNING) alert is raised; at 100% a `FULL_CAPACITY` (CRITICAL) alert is raised as well. Maintenance raises `MAINTENANCE` (INFO).
- One unresolved alert per room and type. Alerts stay open until resolved through the API.
- `PUT` accepts partial bodies. A status or capacity that contradicts the latest measurement returns 409.
- Leaving maintenance with a recorded measurement sets the status from that measurement.
- Deleting a room also deletes its occupancy history and alerts.
- Utilization uses the room's current capacity. Building codes are stored in upper case. Timestamps are UTC.
- There is no authentication: do not expose the API publicly as is.

## Project structure
```text
app/
  __init__.py   application factory and logging
  config.py     environment configuration
  models/       database models and constraints
  routes/       HTTP layer (one blueprint per resource)
  services/     occupancy and alert rules
  schemas/      input validation
  utils/        response format, errors, helpers
  openapi.py    API specification
migrations/     Alembic revisions
scripts/        workflow demo
tests/          Pytest suite
```

## Notes for deployment (M2 and others)
- Install `requirements.txt`, run `flask --app run db upgrade` once per release, then `gunicorn -c gunicorn.conf.py run:app`.
- Set `APP_ENV=production` and `DATABASE_URL`. Probe `GET /health` on `PORT`.
- Run migrations as a separate step, not from every replica.

import os

import pytest

from app import create_app
from app.extensions import db


@pytest.fixture
def app():
    # TEST_DATABASE_URL lets the suite run against a disposable PostgreSQL database.
    url = os.getenv("TEST_DATABASE_URL", "sqlite://")
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": url})
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def building(client):
    body = {"name": "Science", "code": "SCI", "location": "North"}
    return client.post("/api/v1/buildings", json=body).get_json()["data"]


@pytest.fixture
def make_room(client, building):
    def make(name="B204", capacity=40, **extra):
        body = {"building_id": building["id"], "name": name, "capacity": capacity,
                "room_type": "classroom", **extra}
        response = client.post("/api/v1/rooms", json=body)
        assert response.status_code == 201, response.get_json()
        return response.get_json()["data"]

    return make


@pytest.fixture
def record(client):
    def post(room_id, count):
        return client.post("/api/v1/occupancy", json={"room_id": room_id, "current_occupancy": count})

    return post

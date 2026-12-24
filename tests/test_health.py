import pytest

from app.config import database_url
from app.extensions import db


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["data"]["status"] == "healthy"


def test_health_hides_database_errors(client, monkeypatch):
    monkeypatch.setattr(db.session, "execute", lambda *_: 1 / 0)
    response = client.get("/health")
    assert response.status_code == 503
    assert "division" not in response.get_data(as_text=True)


def test_unexpected_error_is_generic(client, monkeypatch):
    monkeypatch.setattr(db.session, "scalars", lambda *_: 1 / 0)
    response = client.get("/api/v1/buildings")
    assert response.status_code == 500
    assert response.get_json()["message"] == "Internal server error"


def test_unknown_route_and_method_use_json(client):
    assert client.get("/nope").get_json()["success"] is False
    assert client.post("/health").status_code == 405


def test_openapi_lists_every_route(app, client):
    documented = client.get("/openapi.json").get_json()["paths"]
    for rule in app.url_map.iter_rules():
        if rule.endpoint.startswith(("static", "docs.", "web.")):
            continue
        path = rule.rule
        for argument in rule.arguments:
            path = path.replace(f"<int(max=2147483647):{argument}>", "{id}")
        for method in rule.methods - {"HEAD", "OPTIONS"}:
            assert method.lower() in documented[path], (method, path)
    assert client.get("/docs").status_code == 200


def test_database_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@h/db")
    assert database_url() == "postgresql+psycopg://u:p@h/db"
    monkeypatch.delenv("DATABASE_URL")
    monkeypatch.setenv("APP_ENV", "production")
    with pytest.raises(RuntimeError):
        database_url()


def test_web_app_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"CampusPulse" in response.data

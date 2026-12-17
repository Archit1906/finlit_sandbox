import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.database import Base, make_engine
from app.core.settings import ROOT, Settings
from app.main import create_app


def test_example_and_database_configuration():
    settings = Settings(_env_file=ROOT / ".env.example")
    engine = make_engine(settings)
    assert engine.dialect.name == "postgresql"
    assert engine.dialect.driver == "psycopg"
    assert not Base.metadata.tables
    engine.dispose()


@pytest.mark.parametrize("override", [
    {"database_url": "sqlite:///demo"}, {"cors_origins": ["*"]},
    {"cors_origins": ["https://example.org/path"]}, {"environment": "unknown"},
])
def test_invalid_configuration(override):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **override)


def test_liveness_and_cors():
    origin = "http://127.0.0.1:3000"
    client = TestClient(create_app(Settings(_env_file=None, cors_origins=[origin])))
    response = client.get("/api/v1/health", headers={"Origin": origin})
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["access-control-allow-origin"] == origin
    denied = client.get("/api/v1/health", headers={"Origin": "https://other.example"})
    assert "access-control-allow-origin" not in denied.headers


def test_production_error_contract():
    client = TestClient(create_app(Settings(_env_file=None, environment="production")))
    response = client.get("/openapi.json")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "http_404"

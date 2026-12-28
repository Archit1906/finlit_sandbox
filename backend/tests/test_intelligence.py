from fastapi.testclient import TestClient

from app.main import app
from app.engines.insights import score


def test_forecast_retired():
    assert TestClient(app).post("/api/v1/lab", json={}).status_code == 404


def test_no_inferred_evidence():
    result = score(dict(cash="0", investments="0", debt="0"), None)
    assert result["coverage"] == 25
    assert result["points"] == ["0.00", None, None, None, None, None]

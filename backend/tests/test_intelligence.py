from decimal import Decimal
from fastapi.testclient import TestClient
import pytest

from app.main import app
from app.engines.insights import score

plan = dict(initial="100.01", monthly="10", target="120.01", annual="0",
            volatility="0", months=2, expense="20", when=1)


def test_projection_timing_and_stress():
    result = TestClient(app).post("/api/v1/lab", json=plan).json()
    assert result["hits"] == 0 and result["baseHits"] == 1000
    assert result["bands"][1]["median"] == "90.01"
    assert result["bands"][2]["median"] == "100.01"
    assert result["bands"][2]["baseline"] == "120.01"


def test_seeded_paths_and_shortfall():
    client = TestClient(app)
    data = {**plan, "annual": "6", "volatility": "14", "expense": "10000"}
    first = client.post("/api/v1/lab", json=data).json()
    assert client.post("/api/v1/lab", json=data).json() == first
    assert first["shortfalls"] == 1000
    for band in first["bands"]:
        assert Decimal(band["low"]) <= Decimal(band["median"]) <= Decimal(band["high"])


@pytest.mark.parametrize("bad", [{"initial": 10}, {"target": "0"}, {"annual": "101"},
                                 {"monthly": "0.001"}, {"months": 121}, {"when": 3}])
def test_invalid_forecast(bad):
    assert TestClient(app).post("/api/v1/lab", json={**plan, **bad}).status_code == 422


def test_no_inferred_evidence():
    result = score(dict(cash="0", investments="0", debt="0"), None)
    assert result["coverage"] == 25
    assert result["points"] == ["0.00", None, None, None, None, None]

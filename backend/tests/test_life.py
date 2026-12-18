import os
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.settings import Settings
from app.engines.life import apply, opening
from app.main import create_app


def test_journal_balance():
    assert apply({}, opening(Decimal("0.01"), Decimal(0), Decimal("123.45")))["cash"] == Decimal("0.01")
    with pytest.raises(ValueError):
        apply({}, {"cash": "1"})


@pytest.fixture
def guest():
    url = os.getenv("FINLIT_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set FINLIT_TEST_DATABASE_URL to a migrated PostgreSQL test database")
    with TestClient(create_app(Settings(database_url=url, environment="test"))) as client:
        assert client.get("/api/v1/life").status_code == 200
        yield client, f"/api/v1/life/{uuid4()}"
        with client.app.state.engine.begin() as db:
            run_id = client.get("/api/v1/life").json()
            for run in run_id:
                for table in ("life_entries", "life_runs"):
                    column = "run_id" if table == "life_entries" else "id"
                    db.execute(text(f"DELETE FROM {table} WHERE {column}=:id"), {"id": run["id"]})


def move(action, revision):
    return dict(action=action, revision=revision, key=str(uuid4()))


start = dict(action="open", source="example", name="Test")


def test_library_is_private_and_tracks_committed_state(guest):
    client, url = guest
    path = "/api/v1/life/library"
    assert client.get(path).json() == []
    client.post(url, json=start).raise_for_status()
    for revision, action in enumerate(["advance", "advance", "loan"] + ["advance"] * 4):
        state = client.post(url, json=move(action, revision)).json()
        response = client.get(path)
        assert response.headers["cache-control"] == "private, no-store"
        assert response.json() == [dict(id=url.split("/")[-1], name="Test", branch=False,
                                        revision=revision + 1, date=state["date"], status=state["status"])]
    with TestClient(client.app) as other:
        assert other.get(path).json() == []
        assert other.get(url).status_code == 404


@pytest.mark.parametrize("method,field,value", [
    ("savings", "cash", "20000.00"), ("sale", "investments", "80000.00"),
    ("credit", "debt", "40000.00"), ("loan", "debt", "40000.00"),
])
def test_preview_cutoff_and_replay(guest, method, field, value):
    client, url = guest
    assert client.post(url, json=start).json()["previews"] == {}
    assert client.post(url, json=move(method, 0)).status_code == 409
    assert client.post(url, json=move("advance", 0)).json()["previews"] == {}
    state = client.post(url, json=move("advance", 1)).json()
    assert client.post(url, json=move("advance", 2)).status_code == 409
    command = move(method, 2)
    paid = client.post(url, json=command).json()
    assert paid["balances"] == state["previews"][method]
    assert paid["balances"][field] == value
    assert paid["balances"]["worth"] == "140000.00"
    for revision in range(3, 7):
        client.post(url, json=move("advance", revision)).raise_for_status()
    assert client.post(url, json=command).json() == paid
    assert client.get(url).json()["status"] == "Complete"
    assert client.post(url, json=move("advance", 7)).status_code == 409


def test_isolation_concurrency_and_precision(guest):
    client, url = guest
    for invalid in ({"cash": 2.5}, {"source": "Stock practice"}, {"investments": "1"}):
        assert client.post(url, json={**start, **invalid}).status_code == 422
    data = {**start, "source": "Financial life", "cash": "39999.99", "debt": "0.01"}
    assert client.post(url, json=data).json()["balances"]["worth"] == "39999.98"
    with TestClient(client.app) as other:
        assert other.get("/api/v1/life").json() == []
        assert other.get(url).status_code == other.post(url, json=data).status_code == 404
    def submit(command):
        return client.post(url, json=command).status_code
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(submit, [move("advance", 0)] * 4)) == [200] * 4
        assert submit(move("advance", 1)) == 200
        for method in ("savings", "sale"):
            assert submit(move(method, 2)) == 409
        assert sorted(pool.map(submit, [move("credit", 2), move("loan", 2)])) == [200, 409]
    assert client.get(url).json()["balances"]["worth"] == "-0.02"


def test_branch_reconciliation_and_isolation(guest):
    client, url = guest
    endpoint = url + "/insights"
    client.post(url, json=start).raise_for_status()
    opening = client.get(endpoint).json()
    assert opening["history"][0]["coverage"] == 45
    assert opening["alternatives"] == {}
    payload = dict(key=str(uuid4()), choice="credit", revision=0)
    assert client.post(endpoint, json=payload).status_code == 409
    for revision, action in enumerate(["advance", "advance", "savings", "advance"]):
        client.post(url, json=move(action, revision)).raise_for_status()
    source = client.get(url).json()
    report = client.get(endpoint).json()
    assert report["history"][3]["score"] == "77.27"
    assert report["history"][3]["coverage"] == 55
    assert client.post(endpoint, json=payload).status_code == 409
    payload["revision"] = 4
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda _: client.post(endpoint, json=payload), range(4)))
    assert all(r.json() == {"id": payload["key"]} for r in results)
    child = "/api/v1/life/" + payload["key"]
    assert client.get(child).json()["balances"] == report["alternatives"]["credit"]["balances"]
    assert client.get(child).json()["history"][:3] == source["history"][:3]
    assert client.post(endpoint, json={**payload, "choice": "loan"}).status_code == 409
    client.post(child, json=move("advance", 4)).raise_for_status()
    assert client.get(url).json() == source
    assert len(client.get(endpoint).json()["branches"]) == 1
    assert len(client.get(endpoint).json()["evidence"]) == 1
    with TestClient(client.app) as other:
        other.get("/api/v1/life")
        assert other.get(child + "/insights").status_code == 404
        assert other.post(endpoint, json=payload).status_code == 404

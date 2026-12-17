from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
route = "/api/v1/planning/summary"
plan = dict(mode="Financial life", example=False, income="1000.10", savings="10.01",
            debt="20", allocations=[dict(category="Rent", kind="Expense", amount="100.11"),
                                    dict(category="Savings", kind="Transfer", amount="200")],
            goals=[dict(name="Trip", target="300", saved="100", deadline="")])


def test_exact_totals_and_transfer_invariant():
    result = client.post(route, json=plan).json()
    assert result["net_worth"] == "-9.99"
    assert result["surplus"] == "899.99"
    assert result["unallocated"] == "699.99"
    assert result["progress"] == ["33.33"]
    assert result["assets"] == {"Cash": "10.01"}
    assert client.post(route, json={**plan, "allocations": []}).json()["net_worth"] == "-9.99"


@pytest.mark.parametrize("change", [
    {"income": 1.01}, {"income": "1e5"}, {"savings": "0.001"}, {"debt": "-1"},
    {"mode": "Crypto practice"}, {"mode": "Stock practice"}, {"holdings": ["100"]},
    {"allocations": [dict(category=" ", kind="Expense", amount="1")]},
])
def test_rejects_invalid_input(change):
    assert client.post(route, json={**plan, **change}).status_code == 422


def test_unset_goal_and_large_balance():
    data = {**plan, "savings": "999999999999.99",
            "goals": [{**plan["goals"][0], "target": "0"}]}
    result = client.post(route, json=data).json()
    assert result["progress"] == [None]
    assert result["net_worth"] == "999999999979.99"


def test_concurrent_replays_isolate_example_holdings():
    def calculate(example):
        return client.post(route, json={**plan, "example": example}).json()["investments"]

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(calculate, [True, False] * 4)) == ["280000.00", "0.00"] * 4

import os
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.settings import Settings
from app.engines.markets import Book
from app.main import create_app
from app.schemas.markets import Command

stocks = "/api/v1/markets/stocks"
crypto = "/api/v1/markets/crypto"


def command(revision=0, action="submit", **data):
    return dict(dict(key=str(uuid4()), revision=revision, action=action,
                     symbol="ARUN", quantity="2"), **data)


@pytest.fixture
def client():
    url = os.getenv("FINLIT_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Supply a migrated PostgreSQL test database")
    with TestClient(create_app(Settings(database_url=url, environment="test"))) as guest:
        guest.get(stocks).raise_for_status()
        yield guest


def test_conservation_and_non_negative_holds():
    book = Book("stocks")
    for i, data in enumerate([command(quantity="30", kind="Limit", limit="900"),
                              command(1, "advance"), command(2, side="Sell")]):
        book.apply(Command(**data), i + 1)
        for asset in ["INR", "ARUN"]:
            assert sum(v for (k, _), v in book.balances.items() if k == asset) == 0
            assert min(book.balance(asset), book.balance(asset, "held")) >= 0


def test_point_in_time_and_reservations(client):
    first = client.get(stocks).json()
    assert all(p["time"] <= first["time"] for q in first["quotes"] for p in q["points"])
    request = command(action="preview", kind="Limit", limit="900", quantity="30")
    assert client.post(stocks, json=request).json()["status"] == "Partial"
    assert client.get(stocks).json() == first
    paid = client.post(stocks, json={**request, "action": "submit"}).json()
    assert paid["held"] == "4500.00" and paid["quotes"][0]["askSize"] == "0"
    assert client.post(stocks, json=command(1)).status_code == 422
    filled = client.post(stocks, json=command(1, "advance")).json()
    assert filled["held"] == "0.00" and filled["quotes"][0]["free"] == "30"
    assert filled["time"] > first["time"]
    assert filled["quotes"][0]["points"][:-1] == first["quotes"][0]["points"]
    pending = command(2, side="Sell", kind="Limit", limit="1000", quantity="30")
    assert client.post(stocks, json=pending).json()["quotes"][0]["held"] == "30"
    assert client.post(stocks, json=command(3, side="Sell")).status_code == 422
    assert client.post(stocks, json=command(3, "cancel", order=3)).json()["quotes"][0]["held"] == "0"


def test_concurrent_replay(client):
    key = command()
    def send(data):
        return client.post(stocks, json=data)
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(send, [key] * 4))
        assert all(r.json() == results[0].json() for r in results)
        assert len(results[0].json()["fills"]) == 1
        assert sorted(r.status_code for r in pool.map(send, [command(1), command(1)])) == [200, 409]
    assert send(key).json() == results[0].json()
    assert send({**key, "quantity": "1"}).status_code == 409
    with TestClient(client.app) as other:
        assert other.get(stocks).json()["revision"] == 0


def test_precision_isolation_and_reset(client):
    for invalid in ["0", "1.5", "1e5", -1, 0.1, "9999999999"]:
        assert client.post(stocks, json=command(quantity=invalid)).status_code == 422
    assert client.post(stocks, json=command(symbol="BTC-INR")).status_code == 422
    assert client.post(crypto, json=command(symbol="BTC-INR", quantity="0.000000001")).status_code == 422
    assert client.get(stocks).json()["cash"] == "100000.00"
    client.post(stocks, json=command()).raise_for_status()
    assert client.post(stocks, json=command(1, "reset")).json()["fills"] == []
    assert client.get(crypto).status_code == 422
    assert client.get("/api/v1/markets/life").status_code == 422


def test_stock_research_and_weighted_average(client):
    def issue(data):
        response = client.post(stocks, json=data)
        response.raise_for_status()
        return response.json()

    start = issue(command(quantity="2"))
    assert len(start["research"]["news"]) == 2
    issue(command(1, "advance"))
    current = issue(command(2, quantity="1"))
    cost = Decimal(current["invested"])
    sale = issue(command(3, side="Sell", quantity="1"))
    assert Decimal(sale["invested"]) == cost - (cost / 3).quantize(Decimal("0.01"))
    closed = issue(command(4, side="Sell", quantity="2"))
    assert closed["invested"] == closed["unrealized"] == "0.00"
    assert closed["realized"] == closed["change"]
    later = issue(command(5, "advance"))
    assert len(later["research"]["news"]) == 3
    assert all(item["time"] <= later["time"] for item in later["research"]["news"])
    for revision in range(6, 17):
        later = issue(command(revision, "advance"))
    assert later["end"] and later["time"] == "01 Jul 2026 15:30 IST"
    assert client.post(stocks, json=command(17)).status_code == 422


def test_retired_market_rejected_before_order(client):
    assert client.post(crypto, json=command(symbol="BTC-INR", quantity="0.00000001")).status_code == 422
    for path in ("/api/v1/ledger/practice/crypto", "/api/v1/account/wallets/practice/crypto"):
        assert client.get(path).status_code == 422
    assert client.get(stocks).json()["equity"] == "100000.00"

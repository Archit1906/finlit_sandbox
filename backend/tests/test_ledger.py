from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request, Response
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.engines import ledger, quotes
from app.schemas.ledger import BookSpec, Cash, Trade
from app.services.access import Credentials
from app.services.ledger import transaction
from test_identity import app, browser, login
from test_life import move, start
from test_markets import command


def cash(revision, amount="100", kind="opening", **kw):
    return Cash(key=uuid4(), revision=revision, amount=amount, kind=kind, tick=12, **kw)


def credentials(app, token):
    return Credentials(Request(dict(type="http", app=app, method="POST",
                                    headers=[(b"cookie", f"finlit_session={token}".encode())])), Response())


@pytest.fixture
def native(app):
    user, token = login(browser(app))
    return app.state.engine, lambda: transaction(app.state.engine, credentials(app, token)), user


def create(open_tx, purpose="life", amount="100"):
    spec = BookSpec(id=uuid4(), purpose=purpose)
    with open_tx() as service:
        assert service.create_book(spec) == service.create_book(spec)
        service.post(spec.id, purpose, cash(0, amount))
    return spec.id


def test_cash_flows_and_precision():
    state = ledger.State("life")
    def apply(kind, amount):
        state.post(cash(len(state.entries), amount, kind))
        return state.valuation(12)["worth"]
    assert apply("opening", "100") == "100.00"
    assert apply("borrowing", "75") == "100.00"
    assert state.balances["INR", "available"] == 175
    assert state.balances["INR", "principal"] == -75
    assert apply("principal_repayment", "25") == "100.00"
    assert apply("interest", "1.01") == "98.99"
    assert apply("savings_contribution", "75") == apply("transfer", "10") == "98.99"
    for kind in ("essential_expense", "discretionary_expense", "fee", "insurance_premium"):
        apply(kind, "1")
    for kind in ("income", "insurance_settlement", "refund"):
        apply(kind, "1")
    assert state.valuation(12)["worth"] == "97.99"
    with pytest.raises(ValueError):
        apply("principal_repayment", "50.01")
    for amount in (1, 1.0, True, "1e5", "-1", "NaN", "1.001", "1000000000000000000"):
        with pytest.raises(ValidationError):
            cash(0, amount)
    assert ledger.consideration(D("0.015"), D("1")) == D("0.02")
    assert ledger.consideration(D("0.025"), D("1")) == D("0.02")
    for size in ("0.005", "100000000000000000"):
        with pytest.raises(ValueError):
            ledger.consideration(D(size), D("10" if size.startswith("1") else "1"))
    with pytest.raises(ValueError):
        ledger.apply({}, {("INR", "available"): D("1"), ("ARUN", "venue"): D("-1")})


def test_retries_locks_and_rollback(native, app):
    engine, open_tx, _ = native
    book = create(open_tx)
    def send(cmd):
        try:
            with open_tx() as service:
                return service.post(book, "life", cmd)
        except HTTPException as exc:
            return exc.status_code

    cmd = cash(1, "20", "essential_expense")
    with ThreadPoolExecutor(4) as pool:
        assert list(pool.map(send, [cmd]*4)) == [2]*4
        assert sorted(pool.map(send, [cash(2, "75", "fee"), cash(2, "75", "fee")])) == [3, 409]
    assert send(cmd) == 2
    assert send(cmd.model_copy(update={"amount": "21"})) == 409
    assert send(cash(3, "6", "fee")) == 422
    with pytest.raises(RuntimeError):
        with open_tx() as service:
            service.post(book, "life", cash(3, "1", "fee"))
            raise RuntimeError("downstream failure")
    with open_tx() as service:
        assert service.balances(book, "life")["INR", "available"] == 5
        assert len(service.journal(book, "life")) == 3
        assert service.journal(book, "life", 1, 1)[0]["revision"] == 2
        assert service.reconstruct(book, "life", 1).balances["INR", "available"] == 100
        with pytest.raises(HTTPException):
            service.balances(book, "crypto")
    _, stranger = login(browser(app))
    with pytest.raises(HTTPException) as denied, transaction(engine, credentials(app, stranger)) as service:
        service.post(book, "life", cash(3, "1", "fee"))
    assert denied.value.status_code == 404


def test_fork_reconcile_and_authorized_correction(native):
    engine, open_tx, user = native
    book = create(open_tx)
    branch = BookSpec(id=uuid4(), purpose="branch", parent_id=book, fork_revision=1)
    args = dict(key=uuid4(), revision=2, target=2, reason="Duplicate charge", tick=12)
    with open_tx() as service:
        service.post(book, "life", cash(1, "5", "fee"))
        service.create_book(branch)
        service.post(branch.id, "branch", cash(1, "20", "interest"))
        assert service.balances(branch.id, "branch")["INR", "available"] == 80
        assert service.balances(book, "life")["INR", "available"] == 95
        with pytest.raises(HTTPException) as denied:
            service.reverse(book, "life", **args)
        assert denied.value.status_code == 403
    with engine.begin() as db:
        db.execute(text("UPDATE app_users SET role='admin' WHERE id=:id"), dict(id=user))
    with open_tx() as service:
        assert service.reverse(book, "life", **args) == service.reverse(book, "life", **args) == 3
        with pytest.raises(HTTPException):
            service.reverse(book, "life", **{**args, "key": uuid4(), "revision": 3})
        assert service.balances(book, "life")["INR", "available"] == 100
        assert service.reconcile(book, "life", uuid4())["matched"]
        assert service.journal(book, "life")[-1]["reversal_of"] == 2
    with engine.begin() as db:
        db.execute(text("UPDATE ledger_balances SET balance=101 WHERE book_id=:b AND account='available'"),
                   dict(b=book))
    with open_tx() as service:
        key = uuid4()
        report = service.reconcile(book, "life", key)
        assert not report["matched"] and report == service.reconcile(book, "life", key)
        assert service.reconstruct(book, "life").balances["INR", "available"] == 100
        with pytest.raises(HTTPException) as drift:
            service.post(book, "life", cash(3, "1", "fee"))
        assert drift.value.status_code == 409


@pytest.mark.parametrize("market,symbol,size", [("stocks", "ARUN", "1"), ("crypto", "BTC-INR", "0.00000001")])
def test_holds_trades_and_marks(native, market, symbol, size):
    _, open_tx, _ = native
    book = create(open_tx, market, "2000")
    key = uuid4()
    with open_tx() as service:
        service.reserve(book, market, revision=1, key=key, commodity="INR", amount="1500", tick=12)
        assert service.reconstruct(book, market).valuation(12)["worth"] == "2000.00"
        price = quotes.quote(market, symbol, 12)["ask"]
        cmd = Trade(kind="purchase", key=uuid4(), revision=2, tick=12, commodity=symbol,
                    reservation=key, price=price, quantity=size)
        for wrong in (dict(price="1.00"), dict(tick=11), dict(reservation=uuid4()),
                      dict(quantity="0.1" if market == "stocks" else "2")):
            with pytest.raises(HTTPException):
                service.post(book, market, cmd.model_copy(update=wrong))
        service.post(book, market, cmd)
        state = service.reconstruct(book, market)
        assert state.balances[symbol, "available"] == D(size)
        assert state.balances["INR", "available"] == 500
        assert state.valuation(12)["marks"][0]["price"] == quotes.quote(market, symbol, 12)["price"]
        assert state.valuation(13)["marks"][0]["dataset"] == quotes.VERSION
        assert state.valuation(quotes.END+1)["worth"] is None
        assert state.balances["INR", "available"] == 500
        assert all("expense" not in a for _, a in state.balances)
        service.release(book, market, key=uuid4(), reservation=key, amount=str(state.holds[key][1]),
                        tick=13, revision=3)
        sell = uuid4()
        service.reserve(book, market, key=sell, commodity=symbol, amount=size, revision=4, tick=13)
        service.post(book, market, Trade(key=uuid4(), revision=5, kind="sale", tick=13,
                     commodity=symbol, quantity=size, price=quotes.quote(market, symbol, 13)["bid"],
                     reservation=sell))
        assert service.balances(book, market)[symbol, "held"] == 0
        assert service.reconcile(book, market, uuid4())["matched"]


def test_database_guards_and_overflow(native):
    engine, open_tx, _ = native
    book = create(open_tx, amount="999999999999999999.99")
    with pytest.raises(HTTPException), open_tx() as service:
        service.post(book, "life", cash(1, "0.01", "income"))
    for sql in ("UPDATE ledger_postings SET amount=1 WHERE book_id=:id",
                "DELETE FROM ledger_receipts WHERE book_id=:id",
                "UPDATE ledger_balances SET balance=0.001 WHERE book_id=:id",
                "UPDATE ledger_balances SET balance='NaN' WHERE book_id=:id"):
        with pytest.raises(IntegrityError), engine.begin() as db:
            db.execute(text(sql), dict(id=book))
    # An unbalanced entry with both legs and a receipt must fail at COMMIT.
    with pytest.raises(IntegrityError, match="unbalanced"), engine.begin() as db:
        db.execute(text("""
            INSERT INTO ledger_transactions(book_id,revision,kind,tick,command,leg_count)
            VALUES (:b,2,'income',12,'{}',2)
        """), dict(b=book))
        db.execute(text("INSERT INTO ledger_receipts VALUES (:b,gen_random_uuid(),2,repeat('a',64))"),
                   dict(b=book))
        db.execute(text("""
            INSERT INTO ledger_postings VALUES (:b,2,'available','INR',2,1),(:b,2,'equity','INR',2,-2)
        """), dict(b=book))
    with open_tx() as service:
        assert len(service.journal(book, "life")) == 1


def test_medical_and_branch_adapter(app):
    client = browser(app)
    run_id, child = str(uuid4()), str(uuid4())
    client.get("/api/v1/life")
    run = "/api/v1/life/" + run_id
    path = "/api/v1/ledger/life/"
    for cmd in (start, move("advance", 0), move("advance", 1), move("loan", 2)):
        original = client.post(run, json=cmd)
        assert original.status_code == 200
    assert client.post(run+"/insights", json=dict(key=child, revision=3, choice="savings")).is_success
    parent = client.get(path+run_id).json()
    assert parent["worth"] == original.json()["balances"]["worth"] == "140000.00"
    assert parent["journal"][1]["postings"] == []
    assert client.get(path+run_id+"?through=2").json()["worth"] == "180000.00"
    alternate = client.get(path+child+"?after=2&limit=1").json()
    assert alternate["purpose"] == "branch" and alternate["parent_id"] == run_id
    assert alternate["journal"][0]["kind"] == "savings"
    assert client.get(path+run_id).json() == parent
    assert client.get(path+child+"?through=4").status_code == 409
    stranger = browser(app)
    stranger.get("/api/v1/life")
    assert stranger.get(path+child).status_code == 404
    with app.state.engine.begin() as db:
        db.execute(text("UPDATE life_runs SET version='unknown' WHERE id=:id"), dict(id=run_id))
    assert client.get(path+run_id).status_code == 409


@pytest.mark.parametrize("market,params", [
    ("stocks", dict(quantity="30.0", kind="Limit", limit="900")),
    ("crypto", dict(symbol="BTC-INR", quantity="0.00000001")),
])
def test_market_adapter_replays_without_import(app, market, params):
    client = browser(app)
    url = "/api/v1/markets/" + market
    path = "/api/v1/ledger/practice/" + market
    assert client.get(path).status_code == 403
    assert client.get(url).is_success
    original = client.post(url, json=command(**params)).json()
    before = client.get(path).json()
    assert before["worth"] == original["equity"]
    if market == "stocks":
        assert any(row["account"] == "held" and D(row["amount"]) == 4500 for row in before["balances"])
    assert client.post(url, json=command(1, "reset")).is_success
    assert client.get(path+"?through=1").json() == before
    assert client.get(path).json()["worth"] == "100000.00"
    with app.state.engine.begin() as db:
        assert not db.scalar(text("SELECT 1 FROM ledger_books WHERE id=:id"), dict(id=before["id"]))
        db.execute(text("UPDATE practice_events SET postings='[]' WHERE book_id=:id AND revision=1"),
                   dict(id=before["id"]))
    assert client.get(path).status_code == 409
    assert client.get(path+"?through=0").json()["worth"] == "100000.00"


def test_pinned_depth_and_reversal_restores_hold(native):
    engine, open_tx, user = native
    book = create(open_tx, "stocks", "100000")
    key = uuid4()
    with engine.begin() as db:
        db.execute(text("UPDATE app_users SET role='admin' WHERE id=:id"), dict(id=user))
    with open_tx() as service:
        service.reserve(book, "stocks", revision=1, key=key, commodity="INR", amount="50000", tick=12)
        cmd = Trade(kind="purchase", key=uuid4(), revision=2, tick=12, commodity="ARUN",
                    reservation=key, price=quotes.quote("stocks", "ARUN", 12)["ask"], quantity="26")
        with pytest.raises(HTTPException):
            service.post(book, "stocks", cmd)
        service.post(book, "stocks", cmd.model_copy(update={"quantity": "25"}))
        with pytest.raises(HTTPException):
            service.post(book, "stocks", cmd.model_copy(update={"key": uuid4(), "revision": 3, "quantity": "1"}))
        service.reverse(book, "stocks", revision=3, key=uuid4(), tick=13, target=3, reason="Invalid fill")
        state = service.reconstruct(book, "stocks")
        assert state.holds[key] == ("INR", D("50000"))
        assert state.balances["ARUN", "available"] == 0
        with pytest.raises(ValueError):
            state.valuation(12)


def test_reservation_isolation(native):
    _, open_tx, _ = native
    book = create(open_tx)
    other = create(open_tx, "stocks")
    first, second = uuid4(), uuid4()
    with open_tx() as service:
        for revision, key in enumerate((first, second), 1):
            service.reserve(book, "life", key=key, revision=revision, tick=12, commodity="INR", amount="40")
        with pytest.raises(HTTPException):
            service.release(book, "life", key=uuid4(), revision=3, tick=12, reservation=first, amount="41")
        with pytest.raises(HTTPException):
            service.release(other, "stocks", key=uuid4(), revision=1, tick=12, reservation=first, amount="1")
        assert service.balances(book, "life")["INR", "available"] == 20
        assert service.balances(other, "stocks")["INR", "available"] == 100

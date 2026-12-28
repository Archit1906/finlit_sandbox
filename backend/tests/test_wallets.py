from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from app.services.ledger import transaction
from test_identity import app, browser, login
from test_ledger import credentials
from test_markets import command
from test_profiles import change, create, key, root, setup

base = "/api/v1/account/wallets"


def opening(profile):
    return dict(profile_id=profile.split("/")[-1], profile_version=1, key=key())


def read(c, path):
    response = c.get(path)
    response.raise_for_status()
    return response.json()


def account(view, kind):
    return next(row for row in view["accounts"] if row["kind"] == kind)


def action(view, verb, **kwargs):
    return dict(action=verb, version=view["version"], revision=view["revision"], key=key(), **kwargs)


def transfer(view, source, target, amount):
    return action(view, "transfer", source=account(view, source)["id"],
                  destination=account(view, target)["id"], amount=amount)


def send(c, path, cmd):
    result = c.post(path, json=cmd)
    result.raise_for_status()
    return read(c, path)


@pytest.fixture
def wallet(app):
    c = browser(app)
    user, token = login(c)
    profile = create(c)
    payload = opening(profile)
    result = c.post(base, json=payload)
    result.raise_for_status()
    path = base + "/" + result.json()["book_id"]
    assert c.post(base, json=payload).json() == result.json()
    view = read(c, path)
    for kind in ("savings", "emergency", "investment_cash", "integrated_stocks"):
        view = send(c, path, action(view, "create", kind=kind))
    return c, path, view, token, profile, user


def test_profile_pin_and_privacy(wallet, app):
    c, path, view, _, profile, user = wallet
    assert view["summary"]["net_worth"] == "60000.00"
    assert view["summary"]["outstanding_liabilities"] == "0.01"
    assert view["context"] == "integrated_virtual"
    assert account(view, "bank")["selected"]
    assert c.post(base, json=opening(profile)).status_code == 409
    assert c.post(profile, json=change("edit", setup={**setup, "savings": "2"})).is_success
    assert c.post(profile, json=change("delete", 2)).status_code == 409
    fresh = browser(app)
    login(fresh, user)
    assert read(fresh, path) == view
    stranger = browser(app)
    assert stranger.get(path).status_code == 401
    login(stranger)
    assert read(stranger, base) == []
    assert stranger.post(base, json=opening(profile)).status_code == 404
    assert stranger.get(path).status_code == 404
    assert stranger.post(path, json=transfer(view, "bank", "savings", "1")).status_code == 404
    assert stranger.get(path+"/accounts/"+account(view, "bank")["id"]+"/history").status_code == 404
    assert c.post(path, json=transfer(view, "bank", "savings", "1"),
                  headers={"x-finlit-session": key()}).status_code == 409


def test_approved_transfers_history_and_lifecycle(wallet):
    c, path, view, *_ = wallet
    initial = view["summary"]
    for source, target in (("bank", "savings"), ("savings", "emergency"),
                           ("emergency", "investment_cash"), ("investment_cash", "bank")):
        cmd = transfer(view, source, target, "100.01")
        view = send(c, path, cmd)
        assert view["summary"]["net_worth"] == initial["net_worth"]
        assert view["summary"]["settled_cash"] == initial["settled_cash"]
        assert c.post(path, json=action(view, "archive", account_id=account(view, target)["id"])).status_code == 409
    assert view["summary"] == initial
    row = account(view, "savings")
    history = path + "/accounts/" + row["id"] + "/history"
    assert [m["postings"][0][2] for m in read(c, history)] == ["100.01", "-100.01"]
    assert read(c, history+"?after=3&limit=1")[0]["revision"] == 4
    for verb in ("select", "archive"):
        view = send(c, path, action(view, verb, account_id=row["id"]))
    assert account(view, "bank")["selected"]
    assert read(c, path+"?archived=true&kind=savings")["accounts"] == [account(view, "savings")]
    assert c.post(path, json=transfer(view, "bank", "savings", "1")).status_code == 422
    assert c.post(path, json=action(view, "create", kind="savings")).status_code == 409
    view = send(c, path, action(view, "restore", account_id=row["id"]))
    assert not account(view, "savings")["archived"]
    assert len(read(c, history)) == 2


def test_reject_cross_book_and_invalid_amounts(wallet):
    c, path, view, *_ = wallet
    second = c.post(base, json=opening(create(c))).json()["book_id"]
    foreign = account(read(c, base+"/"+second), "bank")
    cmd = transfer(view, "bank", "emergency", "1")
    assert c.post(path, json={**cmd, "destination": foreign["id"]}).status_code == 404
    for amount in (1.0, "0", "-1", "1e3", "0.001", "60000.02", "NaN", "1000000000000000000"):
        assert c.post(path, json={**cmd, "amount": amount}).status_code == 422
    for kind in ("integrated_stocks", "liability", "bank"):
        assert c.post(path, json=transfer(view, "bank", kind, "1")).status_code == 422
    assert c.post(path, json=action(view, "create", kind="integrated_crypto")).status_code == 422
    assert c.post(path, json={**cmd, "owner": key()}).status_code == 422
    assert read(c, path) == view


def test_legacy_selection_is_read_only(wallet, app):
    from app.repositories import wallets
    c, path, view, *_ = wallet
    book = UUID(view["book_id"])
    with app.state.engine.begin() as db:
        wallets.create(db, book, "integrated_crypto")
        wallets.select(db, book, "integrated_crypto")
        slot = next(r for r in wallets.accounts(db, book) if r["selected"])
    assert read(c, path) == view
    retired = str(slot["id"])
    assert c.get(path+"/accounts/"+retired+"/history").status_code == 404
    assert c.post(path, json=action(view, "select", account_id=retired)).status_code == 404
    with app.state.engine.begin() as db:
        assert slot in wallets.accounts(db, book)


def test_concurrent_wallet_commands(wallet):
    c, path, view, *_ = wallet
    cmd = transfer(view, "bank", "savings", "100")
    with ThreadPoolExecutor(4) as pool:
        responses = list(pool.map(lambda body: c.post(path, json=body), [cmd]*4))
        assert all(r.is_success and r.json() == responses[0].json() for r in responses)
        assert c.post(path, json={**cmd, "amount": "101"}).status_code == 409
        view = read(c, path)
        assert view["summary"]["savings"] == "100.00"
        commands = [transfer(view, "bank", dest, "40000") for dest in ("savings", "emergency")]
        assert sorted(pool.map(lambda body: c.post(path, json=body).status_code, commands)) == [200, 409]
    assert account(read(c, path), "bank")["available"] == "19900.01"


def test_hold_replay_rollback_and_drift(wallet, app, monkeypatch):
    from app.repositories import wallets
    c, path, view, token, *_ = wallet
    engine = app.state.engine
    book = UUID(view["book_id"])
    with transaction(engine, credentials(app, token)) as ledger:
        ledger.reserve(book, "life", commodity="INR", amount="60000", key=uuid4(), revision=2, tick=5)
    assert c.post(path, json=transfer(view, "bank", "emergency", "1")).status_code == 409
    view = read(c, path)
    assert view["summary"]["reserved_cash"] == "60000.00"
    assert view["summary"]["available_cash"] == "0.01"
    assert view["summary"]["settled_cash"] == "60000.01"
    assert c.post(path, json=transfer(view, "bank", "savings", "0.02")).status_code == 422
    cmd = transfer(view, "bank", "savings", "0.01")

    def fail(*args):
        raise RuntimeError("simulated receipt failure")

    with monkeypatch.context() as patch:
        patch.setattr(wallets, "record", fail)
        with pytest.raises(RuntimeError, match="receipt failure"):
            c.post(path, json=cmd)
    assert read(c, path) == view
    send(c, path, cmd)
    with transaction(engine, credentials(app, token)) as ledger:
        assert ledger.reconstruct(book, "life", 2).balances["INR", "available"] > 60000
        assert ledger.reconstruct(book, "life").valuation(5)["worth"] == "60000.00"
        assert ledger.reconcile(book, "life", uuid4())["matched"]
    with engine.begin() as db:
        db.execute(text("UPDATE ledger_balances SET balance=1 WHERE book_id=:id AND account='held'"), dict(id=book))
    assert c.get(path).status_code == 409


@pytest.mark.parametrize("market,params", [("stocks", dict(kind="Limit", limit="900", quantity="30"))])
def test_independent_valuations(wallet, market, params):
    c, path, view, *_ = wallet
    practice = base+"/practice/"+market
    market_url = "/api/v1/markets/"+market
    read(c, market_url)
    trade = c.post(market_url, json=command(**params)).json()
    actual = read(c, practice)
    assert actual["context"] == "independent_virtual"
    assert actual["summary"]["net_worth"] == trade["equity"]
    assert actual["summary"]["available_cash"] == trade["cash"]
    assert actual["summary"]["reserved_cash"] == trade["held"]
    assert actual["positions"][0]["time"] == trade["time"] == actual["as_of"]
    assert read(c, practice+"?through=0")["positions"] == []
    assert c.post(market_url, json=command(1, "advance")).is_success
    assert read(c, practice+"?through=1") == actual
    assert c.post(base+"/"+actual["book_id"], json=transfer(view, "bank", "savings", "1")).status_code == 404
    assert read(c, path) == view


def test_zero_opening_and_debt_only(app):
    c = browser(app)
    login(c)
    for debt in ("0", "25"):
        profile = c.post(root, json=dict(key=key(), setup={**setup, "savings": "0", "debt": debt})).json()
        receipt = c.post(base, json=opening(profile["id"])).json()
        view = read(c, base+"/"+receipt["book_id"])
        assert view["summary"]["settled_cash"] == "0.00"
        assert view["summary"]["net_worth"] == ("0.00" if debt == "0" else "-25.00")

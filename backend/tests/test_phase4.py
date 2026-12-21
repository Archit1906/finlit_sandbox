"""Fictional cross-module journey and SQL work per request."""
import os
from uuid import uuid4

from sqlalchemy import event, text

from test_identity import account, app, browser, life, login, stocks
from test_life import start
from test_markets import command, crypto
from test_simulations import base, cmd, opening
from test_wallets import account as bucket, read, send, transfer, wallet


def test_returning_owner(wallet, app):
    c, path, view, _, profile, user = wallet
    updated = send(c, path, transfer(view, "bank", "savings", "123.45"))
    assert updated["summary"]["savings"] == "123.45"
    assert updated["summary"]["net_worth"] == view["summary"]["net_worth"]
    saved = c.post(base, json=opening(profile)).json()
    session = base + "/" + saved["id"]
    for rev, action in enumerate(("prepare", "start", "pause", "resume")):
        c.post(session, json=cmd(action, rev)).raise_for_status()
    checkpoint = read(c, session)
    assert checkpoint["state"] == "running"
    books = {}
    for market, order in [(stocks, command()), (crypto, command(symbol="BTC-INR", quantity="0.001"))]:
        read(c, market)
        c.post(market, json=order).raise_for_status()
        books[market] = read(c, market)
    c.post(account+"logout", json={"everywhere": False}).raise_for_status()
    assert c.get(session).status_code == 401
    guest = browser(app)
    run = life+"/"+str(uuid4())
    read(guest, life)
    guest.post(run, json=start).raise_for_status()
    login(guest, user)
    assert guest.get(run).status_code == 404
    claim = guest.post(account+"claim", json={"domain": "life"}).json()
    guest.post(account+"select", json={"context": claim["id"]}).raise_for_status()
    read(guest, run)
    assert guest.get(path).status_code == 404
    guest.post(account+"logout", json={"everywhere": False}).raise_for_status()
    fresh = browser(app)
    login(fresh, user)
    assert read(fresh, path) == updated
    assert read(fresh, session) == checkpoint
    for market, book in books.items():
        assert read(fresh, market) == book


def test_query_work(wallet, app):
    c, path, view, _, profile, _ = wallet
    size = int(os.getenv("FINLIT_AUDIT_SIZE", "3"))
    for _ in range(size):
        c.post(base, json=opening(profile)).raise_for_status()
    statements = []

    @event.listens_for(app.state.engine, "before_cursor_execute")
    def count(conn, cursor, statement, parameters, context, many):
        statements.append(statement)

    def measure(name, method, url, **kwargs):
        statements.clear()
        response = c.request(method, url, **kwargs)
        response.raise_for_status()
        scans = sum("FROM ledger_transactions t JOIN" in q for q in statements)
        print(name, "SQL", len(statements), "journal reads", scans)
        return response.json(), scans

    page, scans = measure("library", "GET", base+"?limit=2")
    assert len(page["items"]) == 2 and scans == 0
    more, scans = measure("next", "GET", base+"?limit=2&before="+page["next_before"])
    assert more["items"] and scans == 0
    assert not {x["id"] for x in more["items"]}.intersection(x["id"] for x in page["items"])
    measure("resume detail", "GET", base+"/"+page["items"][0]["id"])
    _, scans = measure("transfer", "POST", path, json=transfer(view, "bank", "savings", "0.01"))
    assert 1 <= scans <= 3
    history = path + "/accounts/" + bucket(view, "savings")["id"] + "/history?limit=1"
    rows, scans = measure("history", "GET", history)
    assert len(rows) == 1 and scans == 1
    _, scans = measure("overview", "GET", "/api/v1/account/wallets/overview/"+view["profile_id"]+"?version=1")
    assert scans == 1
    # Even a filled first page must fail if final projections disagree.
    with app.state.engine.begin() as db:
        db.execute(text("UPDATE ledger_balances SET balance=1 WHERE book_id=:book AND account='available'"),
                   {"book": view["book_id"]})
    assert c.get(history).status_code == 409

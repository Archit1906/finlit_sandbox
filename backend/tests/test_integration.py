from sqlalchemy import text

from test_identity import account, app, browser, login
from test_profiles import change, create, key, setup
from test_wallets import base, opening, read, send, transfer, wallet


def test_identity_binding_across_domains(app):
    c = browser(app)
    path = account + "identity"
    assert read(c, path) == dict(session_id=None, expires_at=None, contexts={})
    login(c)
    state = read(c, path)
    assert state["session_id"] == c.headers["x-finlit-session"]
    for domain, resource in (("life", "/api/v1/life"), ("practice", "/api/v1/markets/crypto"),
                             ("learning", "/api/v1/education/catalog")):
        response = c.get(resource)
        assert response.headers["x-finlit-context"] == state["contexts"][domain]
        assert c.get(resource, headers={"x-finlit-session": "guest"}).status_code == 409
        assert c.get(resource, headers={"x-finlit-context": key()}).status_code == 409
    other = browser(app)
    login(other)
    for api in (account+"profiles", account+"me", account+"simulations", base, "/api/v1/markets/stocks"):
        assert other.get(api, headers={"x-finlit-session": state["session_id"]}).status_code == 409
    assert other.post(account+"logout", json=dict(everywhere=False),
                      headers={"x-finlit-session": state["session_id"]}).status_code == 409
    assert other.get(path).is_success
    assert c.post(account+"logout", json=dict(everywhere=False)).is_success


def test_dashboard_isolated_locked_revision(wallet, app):
    c, path, view, _, profile, _ = wallet
    overview = base+"/overview/"+view["profile_id"]+"?version="
    second = create(c)
    empty = base+"/overview/"+second.split("/")[-1]+"?version=1"
    assert read(c, empty) == dict(wallet=None, recent=[])
    c.post(base, json=opening(second)).raise_for_status()
    other = browser(app)
    login(other)
    assert other.get(overview+"1").status_code == 404
    assert c.get(overview+"1", headers={"x-finlit-context": key()}).status_code == 409
    for _ in range(4):
        view = send(c, path, transfer(view, "bank", "savings", "0.01"))
    c.post(profile, json=change("edit", setup={**setup, "savings": "200"})).raise_for_status()
    assert c.get(overview+"1").status_code == 409
    result = read(c, overview+"2")
    assert result["wallet"] == view
    assert view["summary"]["savings"] == "0.04"
    assert [item["revision"] for item in result["recent"]] == [6,5,4,3,2]
    assert read(c, empty)["wallet"]["summary"]["savings"] == "0.00"
    with app.state.engine.begin() as db:
        db.execute(text("UPDATE ledger_balances SET balance=2 WHERE book_id=:id AND account='available'"),
                   dict(id=view["book_id"]))
    assert c.get(overview+"2").status_code == 409

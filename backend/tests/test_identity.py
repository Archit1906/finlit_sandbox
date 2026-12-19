import os
from concurrent.futures import ThreadPoolExecutor
from secrets import token_urlsafe
from uuid import uuid4

import pytest
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.settings import Settings
from app.main import create_app
from app.services.access import digest, required_role
from test_life import move, start
from test_markets import command

origin = "http://127.0.0.1:3000"
account = "/api/v1/account/"
life = "/api/v1/life"
stocks = "/api/v1/markets/stocks"
learn = "/api/v1/education/"


@pytest.fixture
def app():
    url = os.getenv("FINLIT_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Needs migrated test PostgreSQL")
    api = create_app(Settings(_env_file=None, environment="test", database_url=url, auth_enabled=True))

    @api.get("/role-check")
    def check(actor=Depends(required_role("admin"))):
        return actor["role"]

    yield api
    api.state.engine.dispose()


def browser(app):
    return TestClient(app, headers={"origin": origin})


def test_production_boundary():
    with pytest.raises(ValueError, match="HTTPS"):
        create_app(Settings(_env_file=None, environment="production", auth_enabled=True))
    secure = "https://practice.example"
    api = create_app(Settings(_env_file=None, environment="production", auth_enabled=True,
                              app_origin=secure, cors_origins=[secure]))
    assert api.state.secure
    client = TestClient(api, base_url=secure)
    assert client.post(account+"logout", json={"everywhere": False}).status_code == 403
    assert client.options(account+"me", headers={
        "Origin": "https://other.example", "Access-Control-Request-Method": "POST"
    }).status_code == 400


def login(client, user=None):
    token = token_urlsafe(32)
    with client.app.state.engine.begin() as db:
        if not user:
            user = db.scalar(text("INSERT INTO app_users(display_name) VALUES('Student') RETURNING id"))
        sid = db.scalar(text("""
            INSERT INTO app_sessions(user_id,digest,expires_at)
            VALUES (:user,:digest,now()+interval '1 hour') RETURNING id
        """), dict(user=user, digest=digest(token)))
    client.cookies.set("finlit_session", token, domain="testserver.local")
    client.headers["x-finlit-session"] = str(sid)
    return user, token


def test_session_security(app):
    c = browser(app)
    assert c.get(account+"me").status_code == 401
    c.cookies.set("finlit_session", "invalid", domain="testserver.local")
    assert c.get(stocks).status_code == 401
    user, token = login(c)
    assert c.get(account+"me").json()["role"] == "student"
    assert c.get("/role-check", headers={"X-Role": "admin"}).status_code == 403
    assert c.post(account+"claim", json=dict(role="admin", domain="life")).status_code == 422
    assert c.post(account+"claim", json=dict(domain="life")).status_code == 404
    assert c.post(account+"claim", json=dict(domain="life", owner_digest=digest(token))).status_code == 422
    for path in [account+"logout", stocks, life+"/"+str(uuid4())]:
        for source in ["", "null", origin+".bad.example"]:
            assert c.post(path, json={}, headers={"origin": source}).status_code == 403
    assert c.post(account+"logout", data={"everywhere": "true"}).status_code == 403
    assert c.post(account+"claim", json={"domain": "life"},
                  headers={"x-finlit-session": str(uuid4())}).status_code == 409
    other = browser(app)
    login(other, user)
    assert c.post(account+"logout", json={"everywhere": False}).status_code == 200
    c.cookies.set("finlit_session", token, domain="testserver.local")
    assert c.get(account+"me").status_code == 401
    assert other.get(account+"me").status_code == 200
    login(c, user)
    assert other.post(account+"logout", json={"everywhere": True}).status_code == 200
    assert c.get(account+"me").status_code == 401


def test_expiry_and_disabled(app):
    c = browser(app)
    user, token = login(c)
    with app.state.engine.begin() as db:
        db.execute(text("UPDATE app_sessions SET expires_at=now() WHERE digest=:d"), dict(d=digest(token)))
    assert c.get(life).status_code == 401
    login(c, user)
    with app.state.engine.begin() as db:
        db.execute(text("UPDATE app_users SET status='disabled' WHERE id=:id"), dict(id=user))
    assert c.get(account+"me").status_code == 401
    assert c.get(learn+"catalog").status_code == 401


def test_atomic_claim_isolation_and_replay(app):
    c, other = browser(app), browser(app)
    run = life+"/"+str(uuid4())
    c.get(life).raise_for_status()
    c.post(run, json=start).raise_for_status()
    for i, action in enumerate(["advance", "advance", "loan"]):
        c.post(run, json=move(action, i)).raise_for_status()
    branch = str(uuid4())
    c.post(run+"/insights", json=dict(key=branch, revision=3, choice="savings")).raise_for_status()
    c.get(stocks).raise_for_status()
    c.post(stocks, json=command()).raise_for_status()
    guest_book = c.get(stocks)
    book = guest_book.json()
    version = c.get(learn+"catalog").json()["version"]
    c.post(learn+"answer", json=dict(version=version, question="upi", choice=1,
                                     request_id=str(uuid4()))).raise_for_status()
    other.cookies.update(c.cookies)
    user, _ = login(c)
    login(other)
    assert len(c.get(account+"me").json()["available"]) == 3
    assert c.get(run).status_code == 404
    assert c.get(stocks).json() != book
    assert c.post(stocks, json=command(), headers={
        "x-finlit-context": guest_book.headers["x-finlit-context"]}).status_code == 409
    for domain in ("life", "practice", "learning"):
        with ThreadPoolExecutor(2) as pool:
            replies = list(pool.map(lambda _: c.post(account+"claim", json=dict(domain=domain)), range(2)))
        assert replies[0].json()["id"] == replies[1].json()["id"]
        selection = dict(context=replies[0].json()["id"])
        assert other.post(account+"claim", json=dict(domain=domain)).status_code == 404
        assert other.post(account+"select", json=selection).status_code == 404
        c.post(account+"select", json=selection).raise_for_status()
    assert len(c.get(account+"me").json()["contexts"]) == 6
    assert c.get(stocks).json() == book
    assert c.get(learn+"catalog").json()["progress"]["upi"]["attempts"] == 1
    for path in [run, run+"/insights", life+"/"+branch]:
        assert c.get(path).status_code == 200
        assert other.get(path).status_code == 404
    assert other.get(learn+"debrief/"+branch).status_code == 404
    assert other.post(learn+"mentor", json=dict(run_id=branch)).status_code == 404
    c.post(account+"logout", json=dict(everywhere=False)).raise_for_status()
    assert c.get(run).status_code == 409  # Reject the previous tab's session marker.
    del c.headers["x-finlit-session"]
    assert c.get(run).status_code == 404
    assert c.get(life).json() == []
    assert c.get(stocks).json() != book
    login(c, user)
    assert len(c.get(account+"me").json()["contexts"]) == 6
    assert c.get(run).status_code == 404


def test_untrusted_draft(app):
    c, other = browser(app), browser(app)
    login(c)
    login(other)
    data = dict(name="Test", mode="Financial life", persona="College student", income="1",
                savings="100.10", expenses="0", debt="0", risk="Low", difficulty="Beginner",
                goals=["Home"], age="", dependents="")
    for change in [dict(income=1), dict(savings="1.111"), dict(owner="abc"), dict(role="faculty")]:
        assert c.post(account+"draft", json={**data, **change}).status_code == 422
    first = c.post(account+"draft", json=data)
    first.raise_for_status()
    assert first.json() == c.post(account+"draft", json=data).json()
    assert len(c.get(account+"me").json()["drafts"]) == 1
    assert not other.get(account+"me").json()["drafts"]
    assert not c.get(life).json()

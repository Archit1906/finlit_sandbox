from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.main import create_app
from test_identity import account, app, browser, life, login
from test_life import move

root = account + "profiles"
setup = dict(name="Riya", persona="College student", income="8000", savings="60000.01",
             essential="1500.50", discretionary="20.01", debt="0.01", goals=["Home"],
             risk="Moderate", difficulty="Beginner", duration_days=30, assistance="Guided")


def key():
    return str(uuid4())


def change(action, version=1, **kwargs):
    return dict(action=action, version=version, key=key(), **kwargs)


def create(client):
    result = client.post(root, json=dict(key=key(), setup=setup))
    result.raise_for_status()
    return root + "/" + result.json()["id"]


def test_no_difficulty_needed(app):
    c = browser(app)
    login(c)
    data = {k: v for k, v in setup.items() if k != "difficulty"}
    response = c.post(root, json=dict(key=key(), setup=data))
    response.raise_for_status()
    path = root + "/" + response.json()["id"]
    assert c.get(path).json()["setup"].get("difficulty") is None
    from test_simulations import base, opening, read
    result = c.post(base, json=opening(path))
    result.raise_for_status()
    assert read(c, base+"/"+result.json()["id"]).get("difficulty") is None


def test_profile_security_and_validation(app):
    c, other = browser(app), browser(app)
    assert c.get(root).status_code == 401
    assert c.post(root, json=dict(key=key(), setup=setup)).status_code == 401
    login(c)
    login(other)
    for invalid in [dict(income=5), dict(savings="1.123"), dict(debt="-1"), dict(essential="NaN"),
                    dict(discretionary="1e3"), dict(name=" "), dict(goals=["Home", "Home"]),
                    dict(duration_days=True), dict(owner=key()), dict(persona="Unknown"),
                    dict(name="bad\0name"), dict(assistance="Unknown"), dict(duration_days=0)]:
        assert c.post(root, json=dict(key=key(), setup={**setup, **invalid})).status_code == 422
    assert not c.get(root).json()["profiles"]
    path = create(c)
    assert other.get(path).status_code == other.get(path+"/versions").status_code == 404
    for action in ("duplicate", "archive", "select", "delete", "restore"):
        assert other.post(path, json=change(action)).status_code == 404
    assert other.post(path, json=change("edit", setup=setup)).status_code == 404
    other.get(life).raise_for_status()
    assert other.post(life+"/"+key(), json=dict(action="open", source="account", name="Test",
                      profile_id=path.split("/")[-1], version=1)).status_code == 404
    assert other.get(life).json() == []


def test_all_personas_and_selection_across_sessions(app):
    first = browser(app)
    user, _ = login(first)
    for persona in ["College student", "Fresh graduate", "Working professional", "Freelancer",
                    "Family breadwinner", "Entrepreneur", "Custom profile"]:
        values = dict(setup, persona=persona, savings="999999999999.99")
        first.post(root, json=dict(key=key(), setup=values)).raise_for_status()
    first.post(account+"logout", json=dict(everywhere=True)).raise_for_status()
    app.state.engine.dispose()
    restarted = create_app(app.state.settings)
    try:
        with browser(restarted) as second:
            login(second, user)
            rows = second.get(root).json()["profiles"]
    finally:
        restarted.state.engine.dispose()
    assert len(rows) == 7
    assert [r["setup"]["persona"] for r in rows if r["active"]] == ["Custom profile"]
    assert all(r["setup"]["savings"] == "999999999999.99" for r in rows)


def test_concurrency_retry_selection_and_history(app):
    c, second = browser(app), browser(app)
    user, _ = login(c)
    login(second, user)
    request = dict(key=key(), setup=setup)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda client: client.post(root, json=request), [c, second]))
    assert results[0].json() == results[1].json()
    path = root+"/"+results[0].json()["id"]
    assert len(second.get(root).json()["profiles"]) == 1
    assert second.get(path).json()["active"]
    assert c.post(root, json={**request, "setup": dict(setup, name="Other")}).status_code == 409
    commands = [change("edit", setup=dict(setup, income=i)) for i in ("10.99", "11.01")]
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda args: args[0].post(path, json=args[1]), zip([c, second], commands)))
    assert sorted(r.status_code for r in results) == [200, 409]
    assert [v["version"] for v in c.get(path+"/versions").json()] == [2, 1]
    budget = dict(allocations=[dict(category="Rent", kind="Expense", amount="1.25")], goals=[])
    c.post(path, json=change("plan", 2, plan=budget)).raise_for_status()
    dup = change("duplicate", 3)
    copy = c.post(path, json=dup).json()
    assert c.post(path, json=dup).json() == copy
    other = root+"/"+copy["id"]
    assert second.get(other).json()["plan"] == budget
    c.post(other, json=change("select")).raise_for_status()
    assert second.get(other).json()["active"] and not c.get(path).json()["active"]
    c.post(other, json=change("archive")).raise_for_status()
    assert c.post(other, json=change("select")).status_code == 409
    c.post(other, json=change("restore")).raise_for_status()
    delete = change("delete")
    assert c.post(other, json=delete).json() == c.post(other, json=delete).json() == copy
    assert second.get(other).status_code == 404


def test_frozen_profile_and_branch(app):
    c = browser(app)
    login(c)
    path = create(c)
    run = life+"/"+key()
    start = dict(action="open", source="account", profile_id=path.split("/")[-1], version=1, name="Week")
    assert c.post(run, json=dict(start, cash="99")).status_code == 422
    opened = c.post(run, json=start).json()
    snapshot = opened["snapshot"]
    assert snapshot["setup"]["income"] == "8000.00"
    assert opened["history"][0]["balances"]["worth"] == "60000.00"
    c.post(path, json=change("edit", setup=dict(setup, savings="1", income="2"))).raise_for_status()
    assert c.post(run, json=start).json() == opened
    assert c.post(life+"/"+key(), json=start).status_code == 409
    assert c.post(run, json=dict(start, version=2)).status_code == 409
    assert len(c.get(life).json()) == 1
    for i, action in enumerate(["advance", "advance", "loan"]):
        c.post(run, json=move(action, i)).raise_for_status()
    branch = key()
    c.post(run+"/insights", json=dict(key=branch, revision=3, choice="savings")).raise_for_status()
    assert c.post(path, json=change("delete", 2)).status_code == 409
    c.post(path, json=change("archive", 2)).raise_for_status()
    assert c.get(run).json()["snapshot"] == c.get(life+"/"+branch).json()["snapshot"] == snapshot
    with pytest.raises(DBAPIError), app.state.engine.begin() as db:
        db.execute(text("UPDATE financial_profile_versions SET payload='{}' WHERE profile_id=:id"),
                   dict(id=start["profile_id"]))

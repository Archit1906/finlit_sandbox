from concurrent.futures import ThreadPoolExecutor
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.engines import simulations as engine
from app.repositories import simulations as repo
from app.schemas.simulations import Complete, Require
from app.services.access import identity, digest
from app.services.simulations import Timeline
from test_identity import app, browser, login
from test_ledger import credentials
from test_profiles import change, create, key, root, setup

base = "/api/v1/account/simulations"


def opening(profile):
    return dict(key=key(), action="create", profile_id=profile.split("/")[-1],
                profile_version=1, start_date="2028-02-29")


def cmd(action, revision, **values):
    return dict(key=key(), action=action, revision=revision, **values)


def read(c, path):
    result = c.get(path)
    result.raise_for_status()
    return result.json()


@pytest.fixture
def saved(app, request, monkeypatch):
    c = browser(app)
    user, token = login(c)
    profile = create(c)
    payload = opening(profile)
    with monkeypatch.context() as patch:
        if getattr(request, "param", None) == "legacy":
            patch.setattr(engine, "VERSIONS", engine.LEGACY)
        elif getattr(request, "param", None) == "cashflow":
            patch.setattr(engine, "VERSIONS", engine.CASHFLOW)
        elif getattr(request, "param", None) == "clock":
            patch.setattr(engine, "VERSIONS", engine.CALENDAR)
        result = c.post(base, json=payload)
    result.raise_for_status()
    assert c.post(base, json=payload).json() == result.json()
    return c, base+"/"+result.json()["id"], profile, user, token


def test_frozen_profile_resume_and_archive(saved, app):
    c, path, profile, user, _ = saved
    initial = read(c, path)
    assert initial["state"] == "created" and initial["checkpoint"]["ledger_cursor"] == 2
    assert initial["checkpoint"]["current_date"] == "2028-02-29"
    assert initial["checkpoint"]["random_state"]["state"]
    assert c.post(profile, json=change("edit", setup={**setup, "savings": "2"})).is_success
    assert c.post(profile, json=change("delete", 2)).status_code == 409
    second = browser(app)
    login(second, user)
    assert read(second, path) == initial
    assert c.post(path, json=cmd("resume", 0)).status_code == 409
    for rev, action in enumerate(("prepare", "start", "pause", "resume", "pause", "archive")):
        request = cmd(action, rev)
        result = second.post(path, json=request)
        result.raise_for_status()
        assert result.json() == c.post(path, json=request).json()
        assert read(c, path)["revision"] == rev+1
    assert read(c, path)["state"] == "archived"
    assert read(second, path+"?through=0") == initial
    assert read(c, path)["checkpoint"]["balances"] == initial["checkpoint"]["balances"]
    assert c.post(path, json=cmd("resume", 6)).status_code == 409
    assert read(c, "/api/v1/account/wallets") == []


def test_owner_scope_and_pagination(saved, app):
    c, path, profile, *_ = saved
    other = browser(app)
    assert other.get(base).status_code == 401
    login(other)
    assert read(other, base)["items"] == []
    assert other.get(path).status_code == other.get(path+"?through=0").status_code == 404
    assert other.post(path, json=cmd("prepare", 0)).status_code == 404
    assert other.post(base, json=opening(profile)).status_code == 404
    assert c.post(base, json={**opening(profile), "seed": "1"}).status_code == 422
    assert c.post(base, json={**opening(profile), "start_date": "9999-12-31"}).status_code == 422
    assert c.post(base, json={**opening(profile), "profile_version": 2}).status_code == 409
    assert c.post(path, json=cmd("prepare", 0), headers={"x-finlit-session": key()}).status_code == 409
    assert c.get(path, headers={"x-finlit-context": key()}).status_code == 409
    for _ in range(2):
        assert c.post(base, json=opening(profile)).is_success
    page = read(c, base+"?limit=2")
    assert len(page["items"]) == 2
    next_url = base+"?before="+page["next_before"]
    assert other.get(next_url).status_code == 404
    last = read(c, next_url)
    assert last["next_before"] is None and path.endswith(last["items"][0]["id"])
    assert len({r["book_id"] for r in page["items"] + last["items"]}) == 3


def test_concurrent_actions(saved):
    c, path, *_ = saved
    payload = cmd("prepare", 0)
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda body: c.post(path, json=body), [payload]*4))
        assert all(r.is_success and r.json()["revision"] == 1 for r in results)
        assert c.post(path, json={**payload, "action": "start", "revision": 1}).status_code == 409
        assert sorted(pool.map(lambda body: c.post(path, json=body).status_code,
                               [cmd("start", 1), cmd("start", 1)])) == [200, 409]
    assert c.post(path, json=cmd("pause", 1)).status_code == 409
    current = read(c, path)
    assert current["revision"] == 2
    assert c.post(path, json=cmd("pause", current["revision"])).is_success


def internal(app, token, path, event, effects=None):
    with app.state.engine.begin() as db:
        timeline = Timeline(db, identity(db, digest(token)), credentials(app, token))
        return timeline.execute(UUID(path.split("/")[-1]), event, effects)


@pytest.mark.parametrize("saved", ["legacy", "clock", "monthly"], indirect=True)
def test_decision_gate_and_fork(saved, app):
    c, path, _, _, token = saved
    for i, action in enumerate(("prepare", "start")):
        c.post(path, json=cmd(action, i)).raise_for_status()
    decision, hold = key(), uuid4()
    event = Require(**cmd("require", 2, decision=dict(id=decision, options=["accept", "decline"]),
                          obligations=[dict(id=key(), amount_inr="1.01", due="2028-03-01")]))
    assert c.post(path, json=event.model_dump(mode="json")).status_code == 422

    def reserve(ledger, book, purpose):
        ledger.reserve(book, purpose, amount="10.01", commodity="INR", key=hold, tick=0, revision=2)

    internal(app, token, path, event, reserve)
    internal(app, token, path, event, reserve)
    pending = read(c, path)
    assert pending["state"] == "decision_required"
    assert pending["checkpoint"]["reservations"][0]["remaining"] == "10.01"
    assert pending["checkpoint"]["obligations"][0]["amount_inr"] == "1.01"
    for action in ("resume", "pause", "archive", "advance", "complete"):
        assert c.post(path, json=cmd(action, 3)).status_code in (409, 422)
    assert c.post(path, json=cmd("choose", 3, decision_id=decision, choice="invalid")).status_code == 409
    c.post(path, json=cmd("choose", 3, decision_id=decision, choice="accept")).raise_for_status()
    parent = read(c, path)
    fork = cmd("fork", 4, decision_id=decision, checkpoint=3, alternative="decline")
    for invalid in (dict(checkpoint=2), dict(alternative="accept"), dict(decision_id=key())):
        assert c.post(path, json={**fork, **invalid}).status_code == 409
    result = c.post(path, json=fork)
    result.raise_for_status()
    assert c.post(path, json=fork).json() == result.json()
    child = base+"/"+result.json()["id"]
    branch = read(c, child)
    assert branch["parent_id"] == parent["id"] and branch["original_choice"] == "accept"
    assert branch["book_id"] != parent["book_id"]
    for prefix, detail in ((path,parent),(child,branch)):
        portfolio = read(c,prefix+f"/portfolio?revision={detail['revision']}")
        assert portfolio["book"]==detail["book_id"] and portfolio["status"]=="unsupported"
    assert branch["checkpoint"]["decisions"][decision] == "decline"
    for field in ("versions", "seed", "random_state", "balances", "reservations", "obligations"):
        assert branch["checkpoint"][field] == pending["checkpoint"][field]
    c.post(child, json=cmd("resume", 0)).raise_for_status()

    def release(ledger, book, purpose):
        ledger.release(book, purpose, amount="10.01", key=uuid4(), reservation=hold, tick=0, revision=3)

    if "clock" in pending["checkpoint"]:
        assert branch["checkpoint"]["clock"] == pending["checkpoint"]["clock"]
        before = read(c, child)
        with pytest.raises(HTTPException) as failure:
            internal(app, token, child, Complete(**cmd("complete", 1)), release)
        assert failure.value.status_code == 409
        assert read(c, child) == before  # Early completion also rolls back the release.
    else:
        internal(app, token, child, Complete(**cmd("complete", 1)), release)
        assert read(c, child)["state"] == "completed"
        assert not read(c, child)["checkpoint"]["reservations"]
    assert read(c, path) == parent
    assert read(c, path+"?through=3") == pending


def test_checkpoint_integrity_and_rollback(saved, app, monkeypatch):
    c, path, *_ = saved
    initial = read(c, path)
    with pytest.raises(IntegrityError), app.state.engine.begin() as db:
        db.execute(text("UPDATE simulation_checkpoints SET snapshot='{}' WHERE simulation_id=:id"),
                   dict(id=initial["id"]))
    with monkeypatch.context() as patch:
        patch.setattr(engine, "VERSIONS", {"engine": "future"})
        assert c.get(path).status_code == 409
    with monkeypatch.context() as patch:
        original = repo.history
        def corrupt(*args):
            rows = [dict(r) for r in original(*args)]
            rows[0]["snapshot"]["balances"][0]["amount"] = "1.00"
            return rows
        patch.setattr(repo, "history", corrupt)
        assert c.get(path).status_code == 409
    with monkeypatch.context() as patch:
        def fail(*args):
            raise RuntimeError("save interrupted")
        patch.setattr(repo, "append", fail)
        with pytest.raises(RuntimeError, match="save interrupted"):
            c.post(path, json=cmd("prepare", 0))
    assert read(c, path) == initial
    with app.state.engine.begin() as db:
        db.execute(text("UPDATE ledger_balances SET balance=1 WHERE book_id=:id AND account='available'"),
                   dict(id=initial["book_id"]))
    assert c.get(path).status_code == 409
    assert c.post(path, json=cmd("prepare", 0)).status_code == 409

from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from pydantic import TypeAdapter, ValidationError
from sqlalchemy import event

from app.engines import ledger
from app.main import create_app
from app.repositories.catalogue import CAPABILITIES, CURRENT, V1, Catalogue
from app.schemas.catalogue import Revision
from test_cashflow import advance, session, start
from test_identity import app, browser, login
from test_simulations import cmd, read
from test_markets import stocks

ROOT = "/api/v1/catalogue"


def test_release():
    with TestClient(create_app()) as c:
        original = c.get(ROOT)
        assert original.status_code == 200
        assert sha256(original.content).hexdigest() == "7ffba618aa8b2c58b63c20195bb73c3cbdc98c106633c6550f84c1848a65ea00"
        assert c.get(ROOT).content == original.content
        assert c.get(ROOT + "/capabilities").json() == CAPABILITIES.model_dump(mode="json")
        assert not CAPABILITIES.execution and CAPABILITIES.market_data == "Unavailable"
        assert c.post(ROOT, json={}).status_code == 405
        assert "set-cookie" not in original.headers
        assert not any(word in original.text.lower() for word in ("crypto", "bnpl", "difficulty", "prediction"))
        assert {i.category for i in V1} == set(CAPABILITIES.categories)
        for item in V1:
            assert item.mode == "Synthetic" and item.status == "Educational only"
            with pytest.raises(ValueError):
                ledger.places(item.symbol)
        assert ledger.places("ARUN") == 0 and ledger.places("BTC-INR") == 8
        assert c.get(ROOT + "/catalogue-v2/edu-001").status_code == 404
        assert c.get(ROOT + "/catalogue-v1/BTC-INR").status_code == 404
        assert c.get(ROOT + "?q=SIM-lOo").json()["total"] == 1
        assert c.get(ROOT + "?q=loom&category=Bonds").json()["items"] == []
        assert c.get(ROOT + "?offset=1&limit=2").json()["items"] == original.json()["items"][1:3]
        for invalid in ("offset=-1", "limit=51", "limit=0", "category=crypto", "q=" + "x"*81):
            assert c.get(ROOT + "?" + invalid).status_code == 422


def test_visibility_and_duplicates():
    assert Catalogue(V1, CURRENT.visible) == CURRENT
    hidden = Catalogue(V1, CURRENT.visible - {"edu-001"})
    assert hidden.search(None, "loom") == () and hidden.revisions[0] == V1[0]
    for field in ("id", "symbol"):
        clash = V1[1].model_copy(update={field: getattr(V1[0], field)})
        with pytest.raises(ValueError):
            Catalogue((V1[0], clash), frozenset())
    with pytest.raises(ValidationError):
        V1[0].symbol = "SIM-NEW"


@pytest.mark.parametrize("index,changes", [
    (0, {"currency":"USD"}), (0, {"sector":" "}), (0, {"precision":3}),
    (0, {"status":"Trade"}), (0, {"version":"latest"}), (0, {"coupon":"5%"}),
    (1, {"minimum":"-500.00"}), (1, {"minimum":"500.001"}), (1, {"minimum":500.0}),
    (1, {"increment":"0.0001"}), (2, {"objective":""}), (3, {"interest":"9%"}),
    (4, {"face_value":"NaN"}), (5, {"unit":"share"}), (5, {"category":"crypto"}),
])
def test_reject(index, changes):
    with pytest.raises(ValidationError):
        TypeAdapter(Revision).validate_python({**V1[index].model_dump(), **changes})


@pytest.mark.parametrize("state", ["running", "paused", "completed"])
def test_isolation(app, state):
    c, path, *_ = session(app, debt="0")
    current = start(c, path)
    if state != "running":
        body = advance(current) if state == "completed" else cmd("pause", current["revision"])
        c.post(path, json=body).raise_for_status()
    practice = read(c, stocks)
    before = read(c, path + "/overview")
    assert before["state"] == state
    journal = path + "/transactions?revision=" + str(before["revision"])
    entries = read(c, journal)
    if state == "running":
        assert before["overview"]["balances"]["Available bank"] == "100000.00"
    other = browser(app)
    login(other)
    assert other.get(path + "/overview").status_code == 404
    calls = []
    def record(*args):
        calls.append(1)
    event.listen(app.state.engine, "before_cursor_execute", record)
    try:
        for item in V1:
            result = c.get(ROOT, params={"category":item.category, "q":item.name.lower()}).json()
            assert result["items"] == [item.model_dump(mode="json")]
            detail = f"{ROOT}/{item.version}/{item.id}"
            assert read(c, detail) == read(other, detail) == result["items"][0]
        assert calls == []
    finally:
        event.remove(app.state.engine, "before_cursor_execute", record)
    assert read(c, stocks) == practice
    assert read(c, journal) == entries
    assert read(c, path + "/overview") == before

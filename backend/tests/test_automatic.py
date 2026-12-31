from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from unittest.mock import patch

from app.services import simulations
from app.repositories import investments
from test_cashflow import session, start, read, advance, post
from test_events import seed, resolve
from test_identity import app, browser
from test_simulations import base, opening, cmd
from test_execution import book, execute
from test_sip import sip


def automatic(app, days=93, events=False, day="2028-01-31", **amounts):
    c, old, token, _ = session(app, days=days, debt="0", **amounts)
    body = dict(opening(read(c, old)["profile_id"]), start_date=day,
                action="create_invest_auto_events" if events else "create_invest_auto")
    with patch.object(simulations, "token_hex", return_value=seed(12)):
        result = post(c, base, body)
    assert post(c, base, body) == result
    path = base + "/" + result["id"]
    start(c, path)
    return c, path


def test_automatic(app):
    c, path = automatic(app)
    execute(c, path, "activate")
    execute(c, path, "fund", amount="2000")
    data = sip(c, path, "create", amount="500", start="2028-01-31")
    p = data["mandates"][0]
    sip(c,path,"process",True,mandate=p["id"],occurrence=p["occurrence"])
    before = read(c,path)
    command = advance(before)
    with patch.object(investments,"append",side_effect=ValueError("rollback")):
        assert c.post(path,json=command).status_code == 409
    assert read(c,path)==before
    with ThreadPoolExecutor(2) as pool:
        a,b = pool.map(lambda _:post(c,path,command),range(2))
    assert a==b
    rows=a["month"]["installments"]
    for _ in range(3):
        rows += post(c,path,advance(read(c,path)))["month"]["installments"]
    assert [r["due"] for r in rows]==["2028-01-31","2028-02-29","2028-03-31","2028-04-30"]
    assert rows[-1]["date"]=="2028-05-02"
    assert len({r["lot"] for r in rows})==4
    assert all(r["observation"]["published"][:10]<r["due"] for r in rows)
    assert read(c,path)["state"]=="completed"
    fresh=browser(app)
    fresh.cookies.update(c.cookies)
    history=book(fresh,path)
    assert history["mandates"][0]["executed"]==4
    assert history["mandates"][0]["contributed"]==history["valuation"]["basis"]
    assert history["valuation"]["net_contributions"]=="2000.00"
    assert history["valuation"]["holding_value"]==history["valuation"]["holdings"][0]["market_value"]
    assert len(history["valuation"]["holdings"][0]["lots"])==4
    assert Decimal(history["investment_cash"])==2000-sum(Decimal(r["amount"]) for r in rows)
    assert read(fresh,path+"/overview") and read(fresh,path+"/timeline")
    assert post(c,path,command)==b


def test_order_and_pause(app):
    c,path=automatic(app,days=31,day="2028-01-30")
    execute(c,path,"activate")
    execute(c,path,"fund",amount="500")
    for i in range(2):
        sip(c,path,"create",amount="500",start="2028-01-31")
    data=sip(c,path,"create",amount="500",start="2028-02-01",end="2028-02-01")
    sip(c,path,"pause",mandate=data["mandates"][-1]["id"])
    before=read(c,path)
    post(c,path,cmd("pause",before["revision"]))
    assert c.post(path,json=advance(read(c,path))).status_code==409
    post(c,path,cmd("resume",before["revision"]+1))
    first=post(c,path,advance(read(c,path)))["month"]["installments"]
    assert first[0]["mandate"]<first[1]["mandate"]
    assert [r["outcome"] for r in first]==["executed","skipped","skipped"]
    assert first[2]["reason"]=="Paused" and not first[1]["ledger"]
    last=post(c,path,advance(read(c,path)))["month"]["installments"]
    assert [r["due"] for r in last]==["2028-02-29"]*2
    assert read(c,path)["state"]=="completed"


def test_decision(app):
    c,path=automatic(app,events=True)
    execute(c,path,"activate")
    execute(c,path,"fund",amount="1000")
    sip(c,path,"create",amount="500",start="2028-02-01")
    first=advance(read(c,path))
    assert post(c,path,first)["pending"]
    assert not book(c,path)["positions"]
    fresh=browser(app)
    fresh.cookies.update(c.cookies)
    pending=read(fresh,path)
    command=resolve(pending,pending["checkpoint"]["pending_decision"]["options"][0])
    assert fresh.post(path,json=command).status_code==409
    fresh.headers["x-finlit-session"]=c.headers["x-finlit-session"]
    response=fresh.post(path,json=command)
    assert response.is_success, response.text
    receipt=response.json()
    assert receipt==post(c,path,command)
    assert receipt["month"]["installments"][0]["outcome"]=="executed"
    assert len(book(c,path)["positions"])==1


def test_no_activation(app):
    c,path=automatic(app,days=1)
    post(c,path,advance(read(c,path)))
    assert book(c,path)["status"]=="uninitialized"

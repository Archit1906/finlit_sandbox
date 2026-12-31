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


def test_net_flows_and_cross_book(app):
    c,path=automatic(app,days=29, income="0",essential="100000")
    execute(c,path,"activate")
    execute(c,path,"fund",amount="1000")
    plan=sip(c,path,"create",start="2028-01-31",amount="500")["mandates"][0]
    other,elsewhere=automatic(app)
    execute(other,elsewhere,"activate")
    sip(other,elsewhere,"cancel",True,mandate=plan["id"])
    assert other.get(path+"/portfolio?revision=5").status_code==404
    row=post(c,path,advance(read(c,path)))["month"]
    assert Decimal(row["outstanding"])>0
    item=row["installments"][0]
    # Jan 28 NAV 100.62. 4969 thousandths cost 499.98078, leaving 500.02.
    assert (item["quantity"],item["executed"])==("4.969","499.98")
    result=book(c,path)
    assert result["investment_cash"]=="500.02"
    # Final cutoff is Feb 28 midnight, before that day's NAV.
    assert result["valuation"]["cutoff"].startswith("2028-02-28")
    assert result["valuation"]["holdings"][0]["observation"]["published"].startswith("2028-02-25")


def test_double_date_and_no_nav(app):
    c,path=automatic(app,day="2027-12-31",days=91)
    execute(c,path,"activate")
    execute(c,path,"fund",amount="3000")
    sip(c,path,"create",start="2028-01-30",amount="500")
    def close():
        return post(c,path,advance(read(c,path)))["month"]["installments"]
    assert len(close())==1 and not close()
    assert [r["due"] for r in close()]==["2028-02-29","2028-03-30"]
    data=book(c,path)
    page=read(c,path+"/portfolio?revision="+str(data["revision"])+"&limit=1")
    assert len(page["receipts"])==2 and page["more"]
    c,path=automatic(app,day="2300-01-01",days=1)
    execute(c,path,"activate")
    execute(c,path,"fund",amount="500")
    sip(c,path,"create",start="2300-01-01",amount="500")
    result=close()[0]
    assert result["outcome"]=="failed" and result["ledger"]==[]
    assert book(c,path)["investment_cash"]=="500.00"


def test_missing_journal_suffix(app):
    c,path=automatic(app)
    execute(c,path,"activate")
    execute(c,path,"fund",amount="500")
    sip(c,path,"create",start="2028-01-31",amount="500")
    before=read(c,path)
    with patch.object(investments,"append",return_value=None):
        assert c.post(path,json=advance(before)).status_code==409
    assert read(c,path)==before


def test_future_changes_and_restart(app):
    from app.main import create_app
    c,path=automatic(app,days=180)
    execute(c,path,"activate")
    execute(c,path,"fund",amount="6000")
    key=sip(c,path,"create",start="2028-02-10",amount="600")["mandates"][0]["id"]
    def close():
        return post(c,path,advance(read(c,path)))["month"]["installments"]
    assert close()[0]["requested"]=="600.00"
    sip(c,path,"modify",amount="900",mandate=key)
    assert close()[0]["requested"]=="900.00"
    sip(c,path,"pause",mandate=key)
    assert close()[0]["reason"]=="Paused"
    sip(c,path,"resume",mandate=key)
    sip(c,path,"modify",amount="500",mandate=key)
    assert close()[0]["requested"]=="500.00"
    saved=sip(c,path,"cancel",mandate=key)
    assert not close()
    assert saved["mandates"][0]["executed"]==3
    assert saved["mandates"][0]["skipped"]==1
    original=book(c,path)
    restarted=create_app(app.state.settings)
    try:
        fresh=browser(restarted)
        fresh.cookies.update(c.cookies)
        assert book(fresh,path)==original
        assert read(fresh,path+"/performance?revision="+str(original["revision"]))["items"][-1]["value"]==original["valuation"]["value"]
    finally:
        restarted.state.engine.dispose()

from uuid import uuid4
from test_identity import app, browser, login
from test_execution import enabled,execute,book
from test_cashflow import advance,read
from test_simulations import cmd


def sip(c,path,op,reject=False,**values):
    state=read(c,path)
    command=dict(action="sip",operation="sip_"+op,key=str(uuid4()),revision=state["revision"],
                 ledger_cursor=state["checkpoint"]["ledger_cursor"],**values)
    result=c.post(path+"/investment-preview",json=command)
    if reject:
        assert result.status_code==409
        return
    result.raise_for_status()
    body=dict(command,proof=result.json()["proof"],confirmed=True)
    first=c.post(path,json=body)
    first.raise_for_status()
    assert first.json()==c.post(path,json=body).json()
    return book(c,path)


def step(c,path):
    c.post(path,json=advance(read(c,path))).raise_for_status()


def test_schedule(app):
    c,path=enabled(app,days=93)
    execute(c,path,"activate")
    execute(c,path,"fund",amount="2000")
    sip(c,path,"create",True,start="2028-01-30",amount="500")
    data=sip(c,path,"create",start="2028-01-31",amount="500",maximum=4)
    plan=data["mandates"][0]
    key=plan["id"]
    assert plan["upcoming"]==["2028-01-31","2028-02-29","2028-03-31","2028-04-30"]
    first=sip(c,path,"process",mandate=key,occurrence=plan["occurrence"])
    assert first["receipts"][0]["outcome"]=="executed"
    assert first["receipts"][0]["observation"]["published"][:10]<plan["start"]
    sip(c,path,"process",True,mandate=key,occurrence=plan["occurrence"])
    sip(c,path,"modify",mandate=key,amount="750")
    sip(c,path,"pause",mandate=key)
    step(c,path)
    data=sip(c,path,"resume",mandate=key)
    assert data["mandates"][0]["next_due"]=="2028-03-31"
    assert data["receipts"][0]["skipped"][0]["due"]=="2028-02-29"
    step(c,path)
    plan=book(c,path)["mandates"][0]
    data=sip(c,path,"process",mandate=key,occurrence=plan["occurrence"])
    assert data["receipts"][0]["requested"]=="750.00"
    after=sip(c,path,"cancel",mandate=key)
    assert after["positions"]==data["positions"] and after["mandates"][0]["next_due"] is None
    assert read(c,path+"/overview")


def test_missing_skip_and_replay(app,monkeypatch):
    from app.engines import execution
    c,path=enabled(app,days=34)
    execute(c,path,"activate")
    p=sip(c,path,"create",amount="500",start="2028-01-31",end="2028-02-29")["mandates"][0]
    data=sip(c,path,"process",mandate=p["id"],occurrence=p["occurrence"])
    assert data["receipts"][0]["outcome"]=="skipped" and not data["positions"]
    execute(c,path,"fund",amount="800")
    step(c,path)
    p=book(c,path)["mandates"][0]
    c.post(path,json=cmd("pause",read(c,path)["revision"])).raise_for_status()
    sip(c,path,"process",True,mandate=p["id"],occurrence=p["occurrence"])
    c.post(path,json=cmd("resume",read(c,path)["revision"])).raise_for_status()
    monkeypatch.setattr(execution,"reference",lambda *args:None)
    data=sip(c,path,"process",mandate=p["id"],occurrence=p["occurrence"])
    assert data["receipts"][0]["outcome"]=="failed"
    assert data["mandates"][0]["status"]=="finished" and data["investment_cash"]=="800.00"
    again=browser(app)
    again.cookies.update(c.cookies)
    assert book(again,path)==data

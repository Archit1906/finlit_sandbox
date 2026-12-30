from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal as D
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.engines.investments import draft, replay
from app.schemas.investments import Entry
from test_identity import app, browser, login
from test_cashflow import session, start
from test_simulations import read
from test_markets import stocks

A, B = uuid4(), uuid4()
FUND = "edu-002"


def entry(cursor, kind, amount=None, quantity=None, related=None, instrument=FUND):
    return Entry(cursor=cursor, account_id=A, book_id=B, effective=date(2028,1,3),
                 request_id=uuid4(), kind=kind, amount=amount, quantity=quantity,
                 instrument=instrument if quantity is not None else None,
                 related=related.request_id if related else None)


def project(events):
    return replay(A,B,events,D("1000.00"))


def test_fifo_full_disposal_and_claims():
    funding = entry(1,"fund","100")
    held = entry(2,"hold_cash","10.01")
    buy = entry(3,"acquire","10.01","0.002",held)
    second = entry(4,"hold_cash","4")
    buy2 = entry(5,"acquire","4","0.001",second)
    lock = entry(6,"hold_units",quantity="0.001")
    first = entry(7,"dispose","7","0.001",lock)
    events = [funding,held,buy,second,buy2,lock,first]
    assert project([funding,funding]).amount("INR","available")==900
    assert project(events[:2]).amount("INR","investment_cash")==D("89.99")
    position = project(events[:-1]).positions()[0]
    assert (position.quantity,position.available,position.reserved)==("0.003","0.002","0.001")
    state = project(events)
    assert state.positions()[0].basis=="9.01"
    assert state.realized[first.request_id]==2
    assert state.amount("INR","investment_cash")==D("85.99")
    assert state.amount("INR","settlement_claim")==7
    last = entry(8,"hold_units",quantity="0.002")
    sale = entry(9,"dispose","8","0.002",last)
    events += [last,sale,entry(10,"settle","7",related=first),entry(11,"settle","8",related=sale),
               entry(12,"fee","1"),entry(13,"income","2"),entry(14,"withdraw","50")]
    state = project(events)
    assert not state.positions() and not state.holds and not state.claims
    assert sum(state.realized.values())==D("0.99")
    assert state.amount("INR","available")+state.amount("INR","investment_cash")==D("1001.99")
    assert state.realized==project(events).realized
    for e in events:
        for unit in ("INR", FUND):
            assert sum(v for (u,_),v in draft(e).items() if u==unit)==0
    for bad in (entry(15,"settle","7",related=first),entry(15,"withdraw","52"),
                entry(15,"hold_units",quantity="0.001"),funding.model_copy(update={"amount":"99"}),
                funding.model_copy(update={"account_id":uuid4()}),funding.model_copy(update={"book_id":uuid4()})):
        with pytest.raises(ValueError):
            project(events+[bad])


def test_release_and_overdraw():
    fund = entry(1,"fund","20")
    hold = entry(2,"hold_cash","20")
    release = entry(3,"release_cash","20",related=hold)
    assert project([fund,hold,release]).amount("INR","investment_cash")==20
    with pytest.raises(ValueError):
        project([fund,hold,entry(3,"withdraw","0.01")])
    with pytest.raises(ValueError):
        project([fund,hold,entry(3,"acquire","19","1",hold)])
    events = [fund,hold,entry(3,"acquire","20","1",hold),entry(4,"hold_units",quantity="1")]
    with pytest.raises(ValueError):
        project(events+[entry(5,"hold_units",quantity="0.001")])
    assert project(events+[entry(5,"release_units",quantity="1",related=events[-1])]).positions()[0].available=="1"


@pytest.mark.parametrize("n",range(1,7))
def test_scales(n):
    key = f"edu-{n:03}"
    entry(1,"hold_units",quantity="0.001" if n in (2,6) else "1",instrument=key)
    with pytest.raises(ValueError):
        entry(1,"hold_units",quantity="0.0001" if n in (2,6) else "0.1",instrument=key)
    for bad in ("-1","0","1.111","NaN","1e9",1.1):
        with pytest.raises(ValueError):
            entry(1,"fund",bad)


INSERT = text("""
    INSERT INTO investment_accounts(id,simulation_id,user_id,owner_digest,book_id,engine,rules,catalogue,basis_policy)
    SELECT :account,id,user_id,owner_digest,coalesce(CAST(:book AS uuid),book_id),
           versions->>'engine','investment-fixture-v1','catalogue-v1','fifo-v1'
    FROM simulation_sessions WHERE id=:simulation
    ON CONFLICT(simulation_id) DO NOTHING
""")


def test_private_empty_and_transaction_boundary(app):
    c,path,*_ = session(app)
    initial = start(c,path)
    practice = read(c,stocks)
    other = browser(app)
    login(other)
    url = path+"/portfolio?revision=2"
    assert other.get(url).status_code==404
    assert c.get(url,headers={"X-FinLit-Context":"wrong"}).status_code==409
    assert c.get(path+"/portfolio?revision=1").status_code==409
    assert c.post(url,json={}).status_code==405
    empty = read(c,url)
    assert empty["status"]=="unsupported" and empty["investment_cash"] is empty["valuation"] is None
    assert empty["transactions"]==empty["positions"]==[]
    assert read(c,stocks)==practice and read(c,path)==initial
    _,another,*_ = session(app)
    db = app.state.engine
    params = dict(account=uuid4(),simulation=UUID(initial["id"]),book=None)
    with db.begin() as conn:
        wrong = conn.scalar(text("SELECT book_id FROM simulation_sessions WHERE id=:id"),
                            dict(id=UUID(another.split("/")[-1])))
    with pytest.raises(IntegrityError):
        with db.begin() as conn:
            conn.execute(INSERT,dict(params,book=wrong))
    with pytest.raises(RuntimeError):
        with db.begin() as conn:
            conn.execute(INSERT,params)
            raise RuntimeError("interrupted")
    assert read(c,url)==empty
    def initialize(_):
        with db.begin() as conn:
            return conn.execute(INSERT,params).rowcount
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(initialize,range(2)))==[0,1]
    fixture = read(c,url)
    assert fixture["status"]=="fixture" and fixture["investment_cash"]=="0.00"
    assert fixture["valuation"] is None and not fixture["execution"]
    assert other.get(url).status_code==404
    assert read(c,path)==initial

    # A committed fixture row cannot reference an unrelated journal or bypass unit checks.
    insert_entry = text("""
        INSERT INTO investment_entries(account_id,book_id,cursor,request_id,effective,kind,instrument,quantity)
        VALUES (:account,:book,1,:request,'2028-01-01','hold_units','edu-001',:quantity)
    """)
    entry_params=dict(account=params["account"],book=UUID(initial["book_id"]),request=uuid4(),quantity=D("1"))
    for override in (dict(book=wrong),dict(quantity=D("0.1"))):
        with pytest.raises(IntegrityError):
            with db.begin() as conn:
                conn.execute(insert_entry,dict(entry_params,**override))
    # A syntactically valid reference to the wrong kind of journal entry must fail reconciliation.
    with db.begin() as conn:
        conn.execute(insert_entry,entry_params)
    assert c.get(url).status_code==409
    assert read(c,path)==initial

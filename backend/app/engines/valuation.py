"""Read-only mark at a verified checkpoint. No current-date or price fallbacks."""
from collections import defaultdict
from datetime import date, datetime, time
from decimal import Decimal as D, ROUND_HALF_EVEN, localcontext

from app.engines import market_data as md
from app.engines.ledger import CENT
from app.engines.monthly import balance
from app.schemas.investments import ASSETS, Mark


def cutoff(s):
    day = min(date.fromisoformat(s["current_date"]), date.fromisoformat(s["clock"]["end_exclusive"])-md.DAY)
    return datetime.combine(day,time.min,md.IST)


def amount(value):
    return None if value is None else format(value.quantize(CENT,rounding=ROUND_HALF_EVEN),".2f")


def percent(value, denominator):
    if value is None or not denominator:
        return None
    return amount(value*100/denominator)


def mark(key, units, when):
    point = md.published_reference(key, when)
    if point is None:
        return None, None
    return (D(point.value) * units).quantize(CENT, rounding=ROUND_HALF_EVEN), point


def household(s, values):
    if "investment" not in s["versions"]:
        return
    extra = balance(s,"investment_cash")+balance(s,"investment_reserved")
    claims = balance(s,"settlement_claim")
    holdings = D(0)
    values["Investment cash"]=extra
    values["Settled cash"]+=extra
    for key in md.SPECS:
        units = sum(D(r["amount"]) for r in s["balances"] if r["commodity"]==key.upper()
                    and r["account"] in ("available","reserved"))
        if units:
            value,_=mark(key,units,cutoff(s))
            if value is None:
                values["Net worth"]=values["Investment holdings"]=values["Investment account value"]=None
                return
            holdings+=value
    values["Investment holdings"]=holdings
    values["Pending settlement"]=claims
    values["Investment account value"]=extra+claims+holdings
    values["Net worth"]+=values["Investment account value"]


def project(context,s,details=True):
    with localcontext() as ctx:
        ctx.prec=64
        ctx.rounding=ROUND_HALF_EVEN
        return _project(context,s,details)


def _project(context,s,details):
    state=context.state
    when=cutoff(s)
    cash=state.amount("INR","investment_cash")
    reserved=state.amount("INR","investment_reserved")
    claims=state.amount("INR","settlement_claim")
    subtotal=cash+reserved+claims
    positions=[]
    classes=defaultdict(D)
    cost,missing=D(0),[]
    for pos in state.positions():
        key=pos.instrument
        value,point=mark(key,D(pos.quantity),when)
        basis=D(pos.basis)
        cost+=basis
        if value is None:
            missing.append(key)
        else:
            subtotal+=value
            classes[pos.category]+=value
        change=None if value is None else value-basis
        positions.append(dict(name=ASSETS[key].name, symbol=ASSETS[key].symbol,
                              average=amount(basis/D(pos.quantity)) if D(pos.quantity) else None, instrument=key,category=pos.category,quantity=pos.quantity,basis=pos.basis,
                              market_value=amount(value),unrealized=amount(change),
                              unrealized_percent=percent(change,basis),
                              observation=point,
                              lots=[dict(id=str(l.acquisition),date=l.acquired.isoformat(),
                                         quantity=str(l.quantity),basis=amount(l.basis))
                                    for l in state.lots[key]] if details else []))
    total=None if missing else subtotal
    for row in positions:
        row["allocation"]=percent(D(row["market_value"]),total) if row["market_value"] else None
    flows=defaultdict(D)
    for e in state.receipts.values():
        if e.kind in ("fund","withdraw","fee","income"):
            flows[e.kind]+=D(e.amount)
    realized=sum(state.realized.values(),D(0))
    unrealized=None if missing else subtotal-cash-reserved-claims-cost
    net=None if missing else total+flows["withdraw"]-flows["fund"]
    if net is not None and net!=realized+unrealized+flows["income"]-flows["fee"]:
        raise ValueError("Portfolio returns do not reconcile")
    exposures={**classes,"Unallocated cash":cash,"Reserved cash":reserved,"Pending settlement":claims}
    return Mark(holding_value=None if missing else amount(subtotal-cash-reserved-claims),
                net_contributions=amount(flows["fund"]-flows["withdraw"]),revision=s["revision"],cursor=s["ledger_cursor"],cutoff=when,missing=missing,
                subtotal=amount(subtotal),value=amount(total),basis=amount(cost),
                realized=amount(realized),unrealized=amount(unrealized),net=amount(net),
                deposits=amount(flows["fund"]),withdrawals=amount(flows["withdraw"]),
                fees=amount(flows["fee"]),income=amount(flows["income"]),holdings=positions,
                allocation=[dict(label=k,value=amount(v),percent=percent(v,total)) for k,v in exposures.items()])

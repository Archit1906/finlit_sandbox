"""events-v1. One PCG64 word per period, including quiet periods."""
from copy import deepcopy
from decimal import Decimal as D
from uuid import UUID, uuid5

from numpy.random import PCG64

from app.engines import clock, debt, expenses, monthly, savings
from app.engines.monthly import inr
from app.schemas.simulations import Clock, EventCheckpoint, Loan

ZERO = D("0.00")
CATALOG = (
    ("medical", "Medical emergency", "An urgent hospital bill needs a decision.", "35000.00"),
    ("vehicle", "Vehicle repair", "A breakdown requires a repair.", "20000.00"),
    ("housing", "Housing repair", "A leaking pipe needs urgent work.", "15000.00"),
    ("family", "Family expense", "Unexpected family travel is necessary.", "8000.00"),
    ("technology", "Technology replacement", "A device needed for work has failed.", "12000.00"),
    ("education", "Education expense", "Required course materials are due.", "6000.00"),
    ("interruption", "Income interruption", "Next period only, simulated income falls by 25%.", "0.00"),
    ("refund", "Unexpected refund", "A one-time virtual refund arrives.", "3000.00"),
)


def draw(state):
    rng = PCG64(0)
    raw = rng.state
    raw["state"] = {k:int(state[k]) for k in ("state","inc")}
    rng.state = raw
    word = int(rng.random_raw())
    next_state = {**state, **{k:str(v) for k,v in rng.state["state"].items()}}
    return word, next_state


def offer(event):
    return Loan(action="loan", key=event["id"], revision=0, ledger_cursor=0, confirmed=True,
                principal=event["amount"], funding="borrow", annual="12", tenure=12,
                automatic=True, category="emergency")


def options(event, funds, bank, book):
    result = {}
    cost = D(event["amount"])
    def source(key, name, limit, goal_id=None):
        paid = min(cost,limit)
        if paid:
            result[key] = dict(label=name, paid=inr(paid), unpaid=inr(cost-paid), goal_id=goal_id,
                               bank=inr(bank-paid if key=="bank" else bank), remaining=inr(limit-paid))
    source("bank","Pay from bank",bank)
    source("emergency","Release emergency reserves",D(funds["emergency"]["balance"]))
    source("general","Release general savings",D(funds["unallocated"]))
    for goal in funds["goals"]:
        source("goal_"+UUID(goal["id"]).hex, "Release "+goal["name"],D(goal["balance"]),goal["id"])
    if len(book["accounts"]) < 32 and all(a["id"] != event["id"] for a in book["accounts"]):
        schedule = debt.projection(event["amount"],"12",12)
        result["loan"] = dict(label="Borrow and pay",paid=inr(cost),unpaid="0.00",bank=inr(bank),
                              annual="12",tenure=12,emi=schedule["emi"],first=event["period"]+1,
                              last=schedule["schedule"][-1]["payment"])
    result["defer"] = dict(label="Record the unpaid bill",paid="0.00",unpaid=inr(cost),bank=inr(bank))
    return result


def generate(previous, month, row):
    word, state = draw(previous["random_state"])
    period = row["period"]
    index = (word*20 // (1 << 64))-12
    if index == 6 and (previous["reduced_period"] == period or not month.plan.closing.remaining_periods
                       or not D(row["income_base"])):
        index = -1
    code,name,description,amount = CATALOG[index] if index >= 0 else ("none","Quiet period","No event.","0.00")
    event = dict(code=code,name=name,description=description,amount=amount,draw=str(word),period=period,
                 id=str(uuid5(month.plan.session_id,f"event/{period}")),next_state=state,
                 version="events-v1",options={},choice=None)
    row.update(event=event,settlement_opening=previous["funds"]["settled"],refund="0.00",event_financing="0.00")
    if 0 <= index < 6:
        event["options"] = options(event,previous["funds"],month.available,row["debt"])
        row["stage"] = "event_decision"
        return
    if code=="refund":
        month.post("refund",event["id"],D(amount))
        row["refund"] = amount
        row["net"] = inr(D(row["net"])+D(amount))
        row["cash_surplus"] = inr(D(row["cash_surplus"])+D(amount))
    finish(previous,month,row,previous["funds"],[])


def pause(previous, money, row):
    event = row["event"]
    data = dict(previous, **money, state="decision_required", revision=previous["revision"]+1,
                pending=row, pending_decision=dict(id=event["id"],options=list(event["options"])),
                random_state=event["next_state"], funds=deepcopy(previous["funds"]), movements=[],
                debt=row["debt"], transactions=row["debt"]["activity"][len(previous["debt"]["activity"]):],
                arrears=list(expenses.outstanding(row)), cumulative_income=row["cumulative_income"])
    savings.reconcile(data,money)
    debt.verify(row["debt"],money)
    return EventCheckpoint.model_validate(data).model_dump(mode="json")


def resume(header, previous, cmd):
    if (not previous.get("pending") or previous["state"]!="decision_required" or not cmd.confirmed
            or cmd.revision!=previous["revision"] or cmd.ledger_cursor!=previous["ledger_cursor"]):
        raise ValueError("Not awaiting this decision")
    row = deepcopy(previous["pending"])
    event = row["event"]
    if row.pop("stage")!="event_decision" or str(cmd.decision_id)!=event["id"]:
        raise ValueError("Mismatched decision")
    funds = deepcopy(previous["funds"])
    bank = D(funds["bank"])
    valid = options(event,funds,bank,row["debt"])
    if valid != event["options"] or cmd.choice not in valid:
        raise ValueError("Unavailable option")
    opening = Clock.model_validate(previous["clock"])
    period = row["period"]
    window = clock.MonthPlan(header["id"],header["book_id"],cmd.revision,cmd.ledger_cursor,opening,
                             clock.calendar_at(opening.start_date,opening.duration_days,period))
    month = monthly.Month(window,bank,row["days"],row["full_days"],D(row["price_index"]))
    choice = cmd.choice
    event["choice"] = choice
    selected = valid[choice]
    paid = D(selected["paid"])
    moves = []
    if choice=="loan":
        terms = offer(event)
        a = debt.add(row["debt"],terms.key,terms,period+1)
        debt.record(row["debt"],a,period,"borrow",paid)
        # No servicing or interest is due on this new contract until next period.
        warnings = row["debt"]["warnings"]
        debt.summarize(row["debt"])
        row["debt"]["warnings"] = warnings
        month.post("borrowing",event["id"],paid)
        row["event_financing"] = inr(paid)
        row["financing"] = inr(D(row["financing"])+paid)
    elif choice not in ("bank","defer"):
        goal = None
        if choice=="emergency":
            bucket = "emergency"
            funds["emergency"]["balance"] = selected["remaining"]
        elif choice=="general":
            bucket = "savings"
            funds["unallocated"] = selected["remaining"]
        else:
            bucket = "goals"
            goal = next(g for g in funds["goals"] if g["id"]==selected["goal_id"])
            goal["balance"] = selected["remaining"]
        key = uuid5(cmd.decision_id,"release")
        from app.schemas.ledger import CashTransfer
        entry = CashTransfer(kind="cash_transfer",tick=period,key=key,revision=cmd.ledger_cursor,
                             source="emergency" if bucket=="emergency" else "savings",
                             destination="available",amount=inr(paid))
        month.entries.append(entry)
        month.available += paid
        funds["withdrawals"] = inr(D(funds["withdrawals"])+paid)
        moves.append(dict(posting=str(key),period=period,date=row["end"],direction="withdraw",bucket=bucket,
                          goal_id=selected.get("goal_id"),label=selected["label"],amount=inr(paid),automatic=False))
    posting = month.post("essential_expense",event["id"],paid)
    row["expenses"].append(dict(source="event-"+event["id"],due_period=period,name=event["name"],
                                classification="essential",allocation="baseline",category="other",
                                amount=event["amount"],paid=inr(paid),unpaid=selected["unpaid"],
                                skipped="0.00",posting=posting))
    for totals in (row,row["cumulative"]):
        for k in ("paid","essential","scheduled"):
            totals[k] = inr(D(totals[k])+(D(event["amount"]) if k=="scheduled" else paid))
    row["outstanding"] = inr(D(row["outstanding"])+D(selected["unpaid"]))
    for field in ("net","cash_surplus"):
        row[field] = inr(D(row[field])-paid)
    finish(previous,month,row,funds,moves)
    return month,row


def finish(previous, month, row, funds, moves):
    event = row["event"]
    original = D(previous["funds"]["emergency"]["balance"])
    if moves:
        savings.refresh(funds,row["end"],month.available,monthly.balance(previous,"held"),-D(row["debt"]["liabilities"]))
    savings.schedule(dict(previous,funds=funds),month,row)
    row["movements"] = moves + row["movements"]
    history = deepcopy(previous["recovery"])
    period = row["period"]
    if event["choice"] or event["code"]=="interruption":
        history.append(dict(id=event["id"],name=event["name"],period=period,impact=event["amount"],
                            choice=event["choice"],payments=[],paid="0.00",borrowed=row["event_financing"],
                            repaid="0.00",reserve_before=inr(original) if event["choice"]=="emergency" else "0.00",
                            depleted=event["options"].get("emergency",{}).get("paid","0.00")
                            if event["choice"]=="emergency" else "0.00"))
    for item in history:
        if item.get("status")=="Recovered":
            continue
        age = period-item["period"]
        if item["choice"] is None and age==1:
            item["impact"]=row["income_loss"]
        for line in row["expenses"]:
            if line["source"]=="event-"+item["id"] and D(line["paid"]):
                item["payments"].append(dict(period=period,amount=line["paid"],posting=line["posting"]))
        paid = debt.total(item["payments"],"amount")
        remaining = D(item["impact"])-paid if item["choice"] else ZERO
        if remaining != sum((D(i["unpaid"]) for i in row["expenses"] if i["source"]=="event-"+item["id"]),ZERO):
            raise ValueError("Event obligation mismatch")
        loan = (next(a for a in row["debt"]["accounts"] if a["id"] == item["id"])
                if item["choice"] == "loan" else None)
        owed = debt.debt_of(loan) if loan else ZERO
        payments = [r for r in row["debt"]["activity"] if loan and r["contract"]==item["id"] and r["kind"]=="repayment"]
        gap = max(ZERO,D(item["reserve_before"])-D(row["funds"]["emergency"]["balance"]))
        status = "Acute event resolved"
        if remaining:
            status = "Outstanding event obligation"
        elif owed:
            status = "Associated debt outstanding"
        elif age or not item["choice"]:
            eligible = (age>0 and previous["reduced_period"] != period and event["code"] in ("none","refund")
                        and not gap and not D(row["outstanding"]) and not D(row["debt"]["dues"])
                        and D(row["cash_surplus"])>=0)
            status = "Recovered" if eligible else "Recovery in progress"
        item.update(age=age,paid=inr(paid),remaining=inr(remaining),loan_balance=inr(owed),
                    repaid=inr(D(item["repaid"])+debt.total(payments,"amount")),reserve_gap=inr(gap),
                    cash_flow=row["cash_surplus"],status=status)
    row["recovery"]=history

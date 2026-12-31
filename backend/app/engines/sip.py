"""Manual monthly mandate events, replayed from immutable simulation commands."""
from datetime import date
from decimal import Decimal
from uuid import UUID, uuid5

from app.engines.clock import anniversary
from app.engines.monthly import inr
from app.schemas.investments import ASSETS

FUND = "edu-002"


def next_date(plan):
    if plan["maximum"] and plan["count"]>=plan["maximum"]:
        return None
    if plan["count"]>=1201:
        return None
    start = date.fromisoformat(plan["start"])
    if start.year * 12 + start.month - 1 + plan["count"] >= 10000 * 12:
        return None
    due = anniversary(start, plan["count"])
    return due if due.isoformat()<plan["exclusive"] and (not plan["end"] or due.isoformat()<=plan["end"]) else None


def advance(plan):
    plan["count"] += 1
    if next_date(plan) is None:
        plan["status"]="finished"


def occurrence(plan,due):
    return str(uuid5(UUID(plan["id"]),due.isoformat()))


def summary(plan,s):
    current = date.fromisoformat(s["current_date"])
    result = dict(plan,next_due=None,upcoming=[],occurrence=None)
    if plan["status"] in ("cancelled","finished"):
        return result
    upcoming = []
    for i in range(12):
        due = next_date(dict(plan,count=plan["count"]+i))
        if due is None:
            break
        upcoming.append(due.isoformat())
    if upcoming:
        due = date.fromisoformat(upcoming[0])
        result.update(next_due=upcoming[0],upcoming=upcoming,occurrence=occurrence(plan,due))
        if plan["status"]=="active":
            result["status"]="due" if current>=due else "upcoming"
        if s["state"] in ("completed","archived"):
            result.update(status="cancelled",reason="Session closed before manual processing.")
    return result


def prepare(context,s,cmd,today,trade,automatic=False):
    op = cmd.operation
    if (cmd.amount is not None)!=(op in ("sip_create","sip_modify")):
        raise ValueError("Check mandate amount.")
    if cmd.amount and Decimal(cmd.amount)<Decimal(ASSETS[FUND].minimum):
        raise ValueError("Fund mandate minimum ₹500.")
    if (cmd.occurrence is not None)!=(op=="sip_process"):
        raise ValueError("Check due occurrence.")
    if op=="sip_create":
        if (cmd.mandate or not cmd.start or cmd.start<today
                or cmd.start.isoformat()>=s["clock"]["end_exclusive"] or cmd.end and cmd.end<cmd.start):
            raise ValueError("Start within this session, with an optional inclusive end.")
        key = str(cmd.key)
        plan = dict(id=key,account=str(context.state.account),simulation=str(context.header["id"]),
                    instrument=FUND,version="sip-monthly-v1",frequency="monthly",funding="investment_cash",
                    start=cmd.start.isoformat(),end=cmd.end and cmd.end.isoformat(),
                    exclusive=s["clock"]["end_exclusive"],maximum=cmd.maximum,count=0,
                    amount=inr(Decimal(cmd.amount)),status="active")
        context.mandates[key]=plan
        return dict(plan=dict(plan))
    plan = context.mandates.get(str(cmd.mandate))
    if not plan or cmd.start or cmd.end or cmd.maximum or plan["status"] in ("finished","cancelled"):
        raise ValueError("Invalid mandate or closed schedule.")
    due = next_date(plan)
    paused = plan["status"]=="paused"
    if op=="sip_process":
        if (paused and not automatic) or s["state"]!="running" or not due or due>today or str(cmd.occurrence)!=occurrence(plan,due):
            raise ValueError("Only the next due installment in a running session can be processed.")
        outcome=dict(due=due.isoformat(),occurrence=str(cmd.occurrence),requested=plan["amount"])
        if paused:
            outcome.update(outcome="skipped",reason="Paused")
        elif ASSETS[FUND].methods!="SIP and lump sum":
            outcome.update(outcome="failed",reason="Inactive or ineligible instrument.")
        elif context.state.amount("INR","investment_cash")<Decimal(plan["amount"]):
            outcome.update(outcome="skipped",reason="Insufficient investment cash.")
        else:
            try:
                outcome.update(trade(FUND,due,plan["amount"],None,False))
                outcome["outcome"]="executed"
            except (ValueError,ArithmeticError) as exc:
                outcome.update(outcome="failed",reason=str(exc))
        advance(plan)
        return dict(outcome,plan=dict(plan))
    if op=="sip_modify":
        if due<=today and not paused:
            raise ValueError("Process the due installment before changing future amounts.")
        plan["amount"]=inr(Decimal(cmd.amount))
    elif op=="sip_cancel":
        plan["status"]="cancelled"
    elif op=="sip_pause" and not paused:
        if due<=today:
            raise ValueError("Process the due installment before pausing.")
        plan["status"]="paused"
    elif op=="sip_resume" and paused:
        plan["status"]="active"
        skipped=[]
        while due and due<=today:
            skipped.append(dict(occurrence=occurrence(plan,due),due=due.isoformat(),outcome="skipped",reason="Paused"))
            advance(plan)
            due=next_date(plan)
        return dict(plan=dict(plan),skipped=skipped)
    else:
        raise ValueError("Invalid mandate transition.")
    return dict(plan=dict(plan))

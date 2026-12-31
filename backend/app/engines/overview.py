"""Read models over a single verified simulation revision. No mutations or speculative draws."""
from decimal import Decimal as D

from app.engines import health, timeline, valuation
from app.engines.monthly import balance, inr
from app.engines.simulations import TRANSITIONS


def capabilities(s):
    state = s["state"]
    if s.get("pending"):
        return ["resolve_event"]
    allowed = [action for origin, action in TRANSITIONS if origin == state
               and action not in ("require", "complete")]
    if state == "running" and "assumptions" in s:
        allowed += ["preview", "advance"]
    if state in ("created","ready","running","paused"):
        if "budget" in s:
            allowed.append("budget")
        if "funds" in s:
            allowed.append("goals")
        if state in ("created","ready") and "schedule" in s:
            allowed.append("configure")
        if state in ("running","paused"):
            if "funds" in s:
                allowed.append("move")
            if "debt" in s:
                allowed.append("debt")
    return allowed


def balances(s):
    if "funds" in s:
        values = timeline.position(s)
        for key in list(values):
            if key.startswith("Goal · "):
                del values[key]
    else:
        assets = sum(balance(s,key) for key in ("available","held","savings","emergency"))
        values = {"Available bank": balance(s,"available"), "Reserved":balance(s,"held"),
                  "Assets":assets, "Net worth":assets+balance(s,"principal")+balance(s,"interest_payable")}
        if "arrears" in s:
            values["Essential obligations"] = sum((D(r["amount"]) for r in s["arrears"]),D(0))
    values["Liabilities"] = -balance(s,"principal")-balance(s,"interest_payable")
    values["Settled cash"] = values.pop("Assets")
    if "debt" in s and values["Liabilities"] != D(s["debt"]["liabilities"]):
        raise ValueError("Liabilities differ from journal")
    if values["Settled cash"]-values["Liabilities"] != values["Net worth"]:
        raise ValueError("Net worth differs from journal")
    valuation.household(s,values)
    return {k:valuation.amount(v) for k,v in values.items()}


def breakdown(month):
    event_paid = sum((D(line["paid"]) for line in month["expenses"]
                      if line["source"].startswith("event-")),D(0))
    return {**month, "event_paid":inr(event_paid)}


def final(rows, totals, values):
    s = rows[-1]["snapshot"]
    if not any(r["snapshot"]["state"]=="completed" for r in rows):
        return None
    result = {"Initial net worth":balances(rows[0]["snapshot"])["Net worth"],
              "Final net worth":values["Net worth"],"Final debt":values["Liabilities"]}
    if "month" not in s:
        return result
    result.update({"Earned income":totals["income"], "Cash expenses paid":totals["essential_expense"]+
                   totals["discretionary_expense"], "Financing inflows":totals["borrowing"],
                   "Principal repaid":totals["principal_repayment"], "Interest accrued":totals["interest_accrual"],
                   "Interest paid":totals["interest_payment"], "Credit purchases":totals["card_purchase"],
                   "Refunds":totals["refund"], "Unpaid essentials":values["Essential obligations"]})
    return {k:valuation.amount(D(v)) if v is not None else None for k,v in result.items()}


def transactions(header, rows, journal, before=None, limit=20):
    end = min(len(journal),before-1 if before is not None else len(journal))
    start = max(0,end-limit)
    items = []
    prior = 0
    for row in rows:
        s = row["snapshot"]
        cursor = s["ledger_cursor"]
        for i in range(max(prior,start),min(cursor,end)):
            items.append(dict(timeline.instruction(journal[i]),cursor=i+1,revision=row["revision"],
                              date=(s.get("pending") or {}).get("end",s["current_date"]),
                              inherited=row["command"]["action"]=="fork"))
        prior = cursor
    return dict(items=items[::-1],more=start>0,revision=rows[-1]["revision"])


def project(header, rows, journal):
    from collections import Counter
    latest = rows[-1]
    s = latest["snapshot"]
    values = balances(s)
    totals, activity = Counter(), Counter()
    closes = [r["snapshot"] for r in rows if r["command"]["action"] in ("resolve_event","advance")
              and not r["snapshot"].get("pending")]
    cursor = (closes[-1] if closes else rows[0]["snapshot"])["ledger_cursor"]
    for index,entry in enumerate(journal):
        cmd = entry.command
        if hasattr(cmd,"amount"):
            totals[cmd.kind] += D(cmd.amount)
            if index>=cursor:
                key = cmd.kind.replace("_"," ")
                if cmd.kind=="cash_transfer":
                    key = f"{cmd.source} → {cmd.destination}"
                activity[key] += D(cmd.amount)
    scores = health.page(header,rows,journal,limit=4)
    goals = s.get("funds",{}).get("goals",[])
    recovery = s.get("recovery",[])
    counts = {}
    if "funds" in s:
        counts.update({"Goals completed":sum(g["status"]=="completed" for g in goals),
                       "Goals overdue":sum(g["overdue"] for g in goals)})
    if "recovery" in s:
        counts.update({"Events at close":sum(r["month"]["event"]["code"]!="none" for r in closes),
                       "Crisis decisions":sum(bool(r["month"]["event"]["choice"]) for r in closes),
                       "Recovered":sum(r["status"]=="Recovered" for r in recovery),
                       "Still recovering":sum(r["status"]!="Recovered" for r in recovery)})
    due = []
    for a in s.get("debt",{}).get("accounts",[]):
        if a["status"]!="open":
            continue
        due.append(dict(name=a["name"],id=a["id"],past=a["due"],
                        installment=a.get("emi") if a.get("remaining") else None,
                        next_boundary=s["clock"]["next_boundary"] if s["state"] not in ("completed","archived","decision_required") else None))
    return dict(persona=header["setup"]["persona"],engine=s["versions"]["engine"],simulation=str(header["id"]),
                revision=s["revision"],cursor=s["ledger_cursor"],completed=s["period"],capabilities=capabilities(s),
                score_version=health.VERSION if scores["latest"] else None,health=scores,balances=values,
                counts=counts,dues=due,final=final(rows,totals,values),activity={k:inr(v) for k,v in activity.items()},
                event_paid=breakdown(s["month"])["event_paid"] if s.get("month") else None)

"""Integrated health v1. Only call after full account and ledger verification."""
from dataclasses import replace
from decimal import Decimal as D, ROUND_HALF_EVEN, localcontext

from app.engines import debt, expenses, insights, monthly, timeline
from app.engines.monthly import balance, inr
from app.schemas.simulations import (BudgetCheckpoint, DebtMonthCheckpoint, EventCheckpoint,
                                     MonthlyCheckpoint, SavingsCheckpoint)

VERSION = "integrated-health-v1"
WEIGHTS = (25, 20, 20, 15, 10, 10)
assert WEIGHTS == insights.WEIGHTS
NAMES = ("Liquidity", "Debt management", "Savings discipline", "Investment diversification",
         "Crisis resilience", "Fraud awareness")
MODELS = {"life-session-v3": MonthlyCheckpoint, "life-session-v4": BudgetCheckpoint,
          "life-session-v5": SavingsCheckpoint, "life-session-v6": DebtMonthCheckpoint,
          "life-session-v7": EventCheckpoint}
ZERO, ONE = D(0), D(1)


def display(value):
    return str(value.quantize(D("0.01"), rounding=ROUND_HALF_EVEN))


def summarize(fractions):
    points = []
    weight = 0
    for value, maximum in zip(fractions, WEIGHTS, strict=True):
        if value is not None:
            if not ZERO <= value <= ONE:
                raise ValueError("Out of range")
            weight += maximum
        points.append(None if value is None else value * maximum)
    earned = sum((p for p in points if p is not None), ZERO)
    score = D(display(earned*100/weight)) if weight else None
    label = None if score is None else ("Strong" if score >= 80 else "Stable" if score >= 60
                                       else "Vulnerable" if score >= 40 else "Critical")
    return dict(score=str(score) if weight else None, earned=display(earned), coverage=weight,
                limited=weight < 50, classification=label,
                missing=[n for n,p in zip(NAMES,points) if p is None],
                points=[display(p) if p is not None else None for p in points])


def liquidity(header, snapshot, month):
    full = replace(month, actual_days=month.full_days)
    required = sum((D(r["amount"]) for r in expenses.charges(header["setup"],snapshot,full)
                    if r["classification"]=="essential"), ZERO)
    cash, reserve = balance(snapshot,"available"), balance(snapshot,"emergency")
    return (min(ONE,(cash+reserve)/required) if required else None,
            dict(bank=inr(cash), emergency=inr(reserve), full_month_essentials=inr(required)),
            f"Bank ₹{inr(cash)} + emergency ₹{inr(reserve)} divided by indexed monthly essentials "
            f"₹{inr(required)}, capped at 100%." if required else "No full-month essential requirement.")


def servicing(snapshot, due):
    assets = sum((balance(snapshot,k) for k in ("available","held","emergency","savings")), ZERO)
    principal = -balance(snapshot,"principal")
    interest = -balance(snapshot,"interest_payable")
    owed = principal+interest
    burden = ONE if not owed else max(ZERO, ONE-owed/assets) if assets else ZERO
    description = (f"Principal ₹{inr(principal)} + interest ₹{inr(interest)} against assets ₹{inr(assets)}. "
                   f"Debt-free share {display(100*burden)}%. ")
    inputs = dict(assets=inr(assets), principal=inr(principal), interest=inr(interest),
                  cumulative_due=inr(due), cumulative_paid=None)
    if not due:
        return burden, inputs, description+"No recorded required payments. Burden only."
    paid = due-D(snapshot["debt"]["dues"])
    if not ZERO <= paid <= due:
        raise ValueError("Unreconciled required payments")
    inputs["cumulative_paid"] = inr(paid)
    return ((burden+paid/due)/2, inputs, description+
            f"Equal weight for cumulative compliance ₹{inr(paid)} of ₹{inr(due)}, including catch-up.")


def savings(snapshot, month):
    if "funds" not in snapshot:
        return None, {}, "No scheduled savings model for this engine."
    f = snapshot["funds"]
    _,emergency,_,goals = timeline.before_schedules(snapshot)
    requested = month.payable(f["general"])
    capped = False
    for item, value in [(f["emergency"],emergency)]+[
            (g,goals[g["id"]]) for g in f["goals"] if g["status"] in ("active","completed")]:
        proposed = month.payable(item["monthly"])
        room = D(item["target"])-value
        capped |= proposed > room
        requested += min(room,proposed)
    actual = D(snapshot["month"]["scheduled_savings"])
    if actual > requested or actual < 0:
        raise ValueError("Invalid savings evidence")
    inputs = dict(actual=inr(actual), requested=inr(requested), days=month.actual_days,
                  full_days=month.full_days, capped=capped, unpaid_essentials=snapshot["month"]["outstanding"],
                  unpaid_debt=snapshot.get("debt",{}).get("dues"))
    text = f"Scheduled ₹{inr(actual)} of ₹{inr(requested)} requested after proration and target caps. "
    if capped:
        text += "Completed or nearly funded targets reduced requests. "
    if not requested:
        return None, inputs, text+"No eligible request."
    if actual < requested:
        if snapshot["arrears"] or D(snapshot.get("debt",{}).get("dues","0")):
            text += "Unpaid essential or debt obligations blocked deposits."
        else:
            text += "Available cash or the period surplus limited deposits."
    return actual/requested, inputs, text


def resilience(snapshot):
    events = snapshot.get("recovery",[])
    if not events:
        return None, {}, "No verified negative event in this history."
    values, evidence, inputs = [], [], []
    for r in events:
        recovered = D(int(r["status"]=="Recovered"))
        value = recovered
        if r["choice"]:
            value = (D(r["paid"])/D(r["impact"])+recovered)/2
        values.append(value)
        inputs.append(dict(id=r["id"], impact=r["impact"], paid=r["paid"] if r["choice"] else None,
                           loan_balance=r["loan_balance"], reserve_gap=r["reserve_gap"], status=r["status"]))
        evidence.append(f"Period {r['period']} · {r['name']} · {r['status']} · "
                        f"impact ₹{r['impact']}, settled ₹{r['paid']}, linked debt ₹{r['loan_balance']}, "
                        f"reserve gap ₹{r['reserve_gap']} · {display(value*100)}%")
    return sum(values)/len(values), dict(events=inputs), "Equal event average. Settlement and recovery split equally. Income cuts use recovery alone. "+" / ".join(evidence)


def unavailable(kind):
    # Future evidence must be owned by this book and pinned to the same closing cursor.
    return None, {}, f"No verified {kind} evidence in this simulation."


def changes(old, current):
    if not old:
        return ["First verified close in this series."]
    result = []
    if old["missing"] != current["missing"] or old["version"] != current["version"]:
        result.append("Assessment basis changed. Compare component evidence before comparing totals.")
    for a,b in zip(old["components"],current["components"]):
        if a["points"] != b["points"]:
            result.append(f"{b['name']} · {a['points'] or 'unassessed'} → {b['points'] or 'unassessed'}. {b['basis']}")
    return result or ["Assessed components and displayed points unchanged."]


def history(header, rows, model):
    results, required = [], ZERO
    for i,row in enumerate(rows):
        s = row["snapshot"]
        action = row["command"]["action"]
        if action not in ("advance","resolve_event") or s.get("pending"):
            continue
        # For interrupted periods the prior row is the event checkpoint.
        opening = rows[i-(2 if action=="resolve_event" else 1)]["snapshot"]
        month = monthly.open_month(header, opening, opening["revision"], opening["ledger_cursor"], model)
        statement = s["month"]
        if s["period"] != len(results)+1 or statement["period"] != s["period"]:
            raise ValueError("Incomplete series")
        book = statement.get("debt",{})
        required += debt.total([a for a in book.get("activity",[]) if a["kind"]=="statement"],"new_due")
        evidence = (liquidity(header,s,month), servicing(s,required), savings(s,month),
                    unavailable("investment"), resilience(s), unavailable("fraud"))
        result = summarize([v for v,_,_ in evidence])
        points = result.pop("points")
        warnings = list(book.get("warnings",[]))
        if s["arrears"]:
            warnings.append(f"Unpaid essentials ₹{statement['outstanding']} are tracked separately from liabilities.")
        result.update(version=VERSION, simulation=str(header["id"]), period=s["period"],
                      closing=s["current_date"], revision=s["revision"], cursor=s["ledger_cursor"],
                      digest=row["digest"], warnings=warnings,
                      components=[dict(name=n, weight=w, points=p, inputs=inputs, basis=detail)
                                  for n,w,p,(_,inputs,detail) in zip(NAMES,WEIGHTS,points,evidence)])
        result["changes"] = changes(results[-1] if results else None, result)
        results.append(result)
    return results


def page(header, rows, journal, before=None, limit=12):
    version = header["versions"]["engine"]
    model = ((EventCheckpoint if "draws" in header["versions"] else DebtMonthCheckpoint)
             if version in ("life-session-v8","life-session-v9") else MODELS.get(version))
    if not model or header["parent_id"]:
        return dict(latest=None, items=[], reason="This engine or branch lacks a complete monthly evidence series.")
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 64, ROUND_HALF_EVEN
        results = history(header,rows,model)
    eligible = [r for r in results if before is None or r["period"]<before]
    return dict(latest=results[-1] if results else None, items=eligible[:-limit-1:-1],
                reason=None if results else "Complete a full decision cycle and close a period to see a score.",
                more=len(eligible)>limit)

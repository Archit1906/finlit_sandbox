"""Read-only views over verified account checkpoints and journal slices."""
from decimal import Decimal as D
from uuid import uuid5

from app.engines.monthly import inr

CATEGORIES = ("session", "month", "cash", "debt", "savings", "event", "decision", "recovery")


def before_schedules(snapshot):
    """Undo only the verified automatic transfer suffix on a copy of the closing buckets."""
    f = snapshot["funds"]
    bank, emergency, general = map(D, (f["bank"], f["emergency"]["balance"], f["unallocated"]))
    goals = {g["id"]: D(g["balance"]) for g in f["goals"]}
    for m in snapshot["movements"]:
        if not m["automatic"]:
            continue
        value = D(m["amount"])
        bank += value
        if m["bucket"] == "emergency":
            emergency -= value
        elif m["bucket"] == "savings":
            general -= value
        else:
            goals[m["goal_id"]] -= value
    if min(bank, emergency, general, *goals.values()) < 0 or (
            bank + D(f["reserved"]) + emergency + general + sum(goals.values()) != D(f["settled"])):
        raise ValueError("Cannot reproduce intermediate balances")
    return bank, emergency, general, goals


def position(s, intermediate=False):
    f = s["funds"]
    if intermediate:
        bank, emergency, general, goals = before_schedules(s)
    else:
        bank, emergency, general = map(D, (f["bank"], f["emergency"]["balance"], f["unallocated"]))
        goals = {g["id"]: D(g["balance"]) for g in f["goals"]}
    result = {"Available bank": bank, "Reserved": D(f["reserved"]), "Emergency": emergency,
              "General savings": general, "Goal allocations": sum(goals.values(), D(0)),
              "Essential obligations": sum((D(r["amount"]) for r in s["arrears"]), D(0)),
              "Assets": D(f["settled"]), "Net worth": D(f["net_worth"])}
    for g in f["goals"]:
        result[f"Goal · {g['name']} · {g['id']}"] = goals[g["id"]]
    if "debt" in s:
        for kind, name in (("loan", "Loan principal"), ("card", "Card principal")):
            result[name] = sum((D(a["principal"]) for a in s["debt"]["accounts"] if a["kind"] == kind), D(0))
        result["Unassigned principal"] = D(s["debt"]["unassigned"])
        result["Interest payable"] = D(s["debt"]["interest"])
    return result


def comparison(previous, current, immediate):
    if not previous or "funds" not in previous:
        return []
    old, new = position(previous), position(current, immediate)
    def label(name):
        if "investment" in current.get("versions", {}) and name in ("Assets", "Net worth"):
            return name + " excluding investments"
        return name
    return [dict(name=label(k), before=inr(v), after=inr(new[k]), change=inr(new[k]-v))
            for k, v in old.items() if k in new]


def evaluate(changes, transactions, recovery=None):
    facts, lessons = [], []
    labels = {r["name"]: D(r["change"]) for r in changes}
    for name, delta in labels.items():
        if delta:
            verb = "increased" if delta > 0 else "decreased"
            facts.append(f"{name} {verb} by ₹{inr(abs(delta))}.")
    for t in transactions:
        if t["kind"] == "interest_accrual":
            facts.append(f"Interest accrued ₹{t['amount']}.")
        if t["kind"] == "borrowing":
            lessons.append("Borrowing adds an equal cash inflow and liability. Spending the proceeds reduces assets.")
        if t["kind"] == "interest_payment":
            lessons.append("Paying accrued interest settles a payable. Its expense was recognized earlier.")
    if labels:
        liquidity = labels["Available bank"] + labels["Emergency"]
        facts.append(f"Change in liquid cash ₹{inr(liquidity)}.")
        if labels["Goal allocations"] < 0:
            lessons.append("A release reduces the amount earmarked for a goal.")
        if labels["Essential obligations"] > 0:
            lessons.append("Unpaid essentials take priority over future optional spending.")
        if labels["Emergency"] < 0:
            lessons.append("A lower emergency balance leaves less cash available for another shock.")
    if recovery:
        facts.append(f"Recovery at close · {recovery['status']}.")
        lessons.append("Immediate payment and financial recovery are separate milestones.")
    if not facts:
        facts.append("No immediate change to the recorded financial balances.")
    return dict(facts=facts, lessons=lessons)


def instruction(entry):
    cmd = entry.command
    return dict(id=str(cmd.key), kind=cmd.kind, amount=getattr(cmd, "amount", None),
                postings=[f"{account} {value} {unit}" for (account, unit), value in sorted(entry.legs.items())])


def entries(header, rows, journal):
    result = []
    latest = {r["id"]: r for r in rows[-1]["snapshot"].get("recovery", [])}
    previous = None
    for row in rows:
        s, cmd = row["snapshot"], row["command"]
        action, rev = cmd["action"], row["revision"]
        monthly = action in ("advance", "resolve_event")
        pending = s.get("pending")
        statement = (pending or s.get("month")) if monthly else None
        date = statement["end"] if statement else s["current_date"]
        period = statement["period"] if statement else s["period"]
        if action in ("move","loan","card","purchase","repay","close_card","goal","reserve_plan"):
            period += 1
        start = previous["ledger_cursor"] if previous else (s["ledger_cursor"] if action == "fork" else 0)
        transactions = [instruction(e) for e in journal[start:s["ledger_cursor"]]]
        by_key = {t["id"]: t for t in transactions}
        sequence = 0

        def add(category, title, description, refs=None, **details):
            nonlocal sequence
            if details.get("comparison") or any(t["kind"]=="interest_accrual" for t in refs or []):
                at_close = next((r for r in s.get("recovery",[]) if r["id"]==details.get("decision_id")), None)
                details["evaluation"] = evaluate(details.get("comparison",[]), refs or [], at_close)
            result.append(dict(id=str(uuid5(header["id"], f"timeline-v1/{rev}/{sequence}")),
                               simulation=str(header["id"]), date=date, period=period, revision=rev,
                               sequence=sequence, category=category, title=title, description=description,
                               transactions=refs or [], **details))
            sequence += 1

        if not previous:
            add("session", "Simulation initialized", s["versions"]["engine"], transactions)
        decision = action == "resolve_event"
        event = statement.get("event") if statement else None
        moves = s.get("movements", [])
        scheduled = {m["posting"] for m in moves if m["automatic"]}
        effects = [t for t in transactions if t["id"] not in scheduled]
        if action in ("invest", "sip"):
            add("session", "Investment instruction" if action == "invest" else "SIP instruction",
                cmd["operation"].replace("_", " ").capitalize() + " · See Life portfolio for receipt", effects)
        if action in ("loan","card","purchase","repay","close_card","move"):
            label = {"loan":"Loan created", "card":"Card opened", "purchase":"Credit purchase",
                     "repay":"Repayment", "close_card":"Card closed", "move":"Manual transfer"}[action]
            activity = s["transactions"][-1] if s.get("transactions") else None
            detail = (f"{activity['name']} · ₹{activity['amount']} " + cmd.get("description","")
                      if activity else moves[0]["label"])
            add("savings" if action=="move" else "debt", label, detail, effects,
                comparison=comparison(previous, s, False), decision_id=cmd["key"], status="resolved")
        if monthly and statement.get("installments"):
            effects = [t for t in effects if t["kind"] != "investment"]
            for item in statement["installments"]:
                add("session", "Automatic SIP · " + item["outcome"],
                    f"Due {item['due']} · Booked {item['date']} · ₹{item['executed']}",
                    [by_key[key] for key in item["ledger"]])
        if monthly and not decision:
            # Enrich existing entries without shifting stable sequence numbers.
            carried = {line["posting"]: line for line in statement["expenses"]
                       if line["due_period"] < period and D(line["paid"])}
            for tx in effects:
                kind = tx["kind"]
                title, detail = kind.replace("_"," ").capitalize(), f"₹{tx['amount']}"
                if tx["id"] in carried:
                    line = carried[tx["id"]]
                    title = line["name"]+" · payment on earlier obligation"
                    detail = f"Paid ₹{line['paid']} · Remaining ₹{line['unpaid']}"
                add("debt" if kind in ("principal_repayment","interest_payment","interest_accrual") else "cash",
                    title, detail, [tx])
            for a in s.get("debt", {}).get("accounts", []):
                if D(a["due"]):
                    add("debt", a["name"]+" · payment shortfall", f"₹{a['due']} still due · {a['id']}")
        if event and event["code"] != "none":
            uid = event["id"]
            if not decision:
                add("event", event["name"], event["description"]+" · ₹"+event["amount"],
                    [t for t in effects if t["kind"]=="refund"], event_id=uid)
            if pending or decision:
                add("decision", event["name"], event["description"], effects if decision else [],
                    status="pending" if pending else "resolved", decision_id=uid,
                    amount=event["amount"], options=event["options"], choice=event["choice"],
                    comparison=comparison(previous,s,True) if decision else [],
                    recovery=latest.get(uid) if decision else None)
        if action in ("require","choose"):
            recorded = (s if action=="require" else previous)["pending_decision"]
            add("decision","Recorded decision","Detailed financial comparison unavailable.", transactions,
                decision_id=recorded["id"], legacy_options=recorded["options"], choice=cmd.get("choice"),
                status="pending" if action=="require" else "resolved")
        for move in moves:
            if move["automatic"] or decision:
                add("savings", move["label"]+" · "+move["direction"], "₹"+move["amount"], [by_key[move["posting"]]])
        if previous:
            for section, collection, field, category in (("funds","goals","status","savings"),
                                                         ("debt","accounts","status","debt")):
                old = {a["id"]:a[field] for a in previous.get(section,{}).get(collection,[])}
                for a in s.get(section,{}).get(collection,[]):
                    if old.get(a["id"]) != a[field] and (category=="savings" or a[field]=="closed"):
                        add(category, a["name"]+" · "+a[field], f"Balance ₹{a.get('balance',a.get('outstanding'))}")
        if statement and not pending:
            prior = {r["id"]:r["status"] for r in previous.get("recovery",[])}
            for r in s.get("recovery",[]):
                if prior.get(r["id"]) != r["status"]:
                    add("recovery", r["name"], r["status"], decision_id=r["id"],
                        recovery=r)
            add("month","Period closed",f"Income ₹{statement['income']} · Expenses paid ₹{statement['paid']} · Bank ₹{statement['closing']}")
        if s["state"] == "completed" and previous["state"] != "completed":
            add("session","Simulation completed","Final verified checkpoint", transactions if not monthly else [])
        previous = s
    return result


def page(header, rows, journal, period=None, category=None, offset=0, limit=20, entry=None):
    items = [item for item in entries(header,rows,journal)
             if (period is None or item["period"]==period) and (not category or item["category"]==category)
             and (not entry or item["id"]==str(entry))]
    return dict(items=items[offset:offset+limit], revision=rows[-1]["revision"],
                categories=CATEGORIES, total=len(items), engine=header["versions"]["engine"])

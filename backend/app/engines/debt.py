"""debt-v1. Nominal annual percentages, monthly billing, no capitalization."""
from copy import deepcopy
from decimal import Decimal as D, ROUND_HALF_EVEN, localcontext
from uuid import uuid5

from app.engines.monthly import balance, inr
from app.schemas.ledger import Cash
from app.schemas.simulations import DebtMonthCheckpoint

ZERO = D("0.00")


def rounded(value):
    return value.quantize(D("0.01"), rounding=ROUND_HALF_EVEN)


def interest(base, annual, days=1, full=1):
    with localcontext() as ctx:
        ctx.prec = 64
        return rounded(base * D(annual) * days / (1200 * full))


def emi(amount, annual, tenure):
    if not 0 < amount or not 0 <= D(annual) <= 100 or not 1 <= tenure <= 600:
        raise ValueError("Invalid loan terms")
    with localcontext() as ctx:
        ctx.prec = 64
        r = D(annual)/1200
        return rounded(amount*r/(1-(1+r)**(-tenure)) if r else amount/tenure)


def projection(principal, annual, tenure, installment=None):
    value = D(principal)
    due = emi(value, annual, tenure) if installment is None else D(installment)
    rows = []
    for i in range(1, tenure+1):
        if not value:
            break
        cost = interest(value, annual)
        payment = value+cost if i == tenure else min(value+cost, due)
        value -= payment-cost
        rows.append(dict(number=i, interest=inr(cost), principal=inr(payment-cost),
                         payment=inr(payment), balance=inr(value)))
    return dict(emi=inr(due), schedule=rows)


def initial(setup):
    return dict(unassigned=setup["debt"], accounts=[], activity=[], warnings=[], streak=0)


def total(items, key):
    return sum((D(row[key]) for row in items), ZERO)


def debt_of(a):
    return D(a["principal"]) + D(a["interest"])


def account(book, key):
    for a in book["accounts"]:
        if a["id"] == str(key) and a["status"] == "open":
            return a
    raise ValueError("Contract unavailable")


def add(book, key, cmd, period):
    if len(book["accounts"]) >= 32 or D(cmd.annual)>100:
        raise ValueError("Contract limit or rate")
    a = dict(id=str(key), kind=cmd.action, annual=cmd.annual, automatic=cmd.automatic,
             start=period, status="open", interest="0.00", dues=[], due="0.00")
    if cmd.action == "loan":
        value = D(cmd.principal)
        if cmd.funding == "opening":
            if value > D(book["unassigned"]):
                raise ValueError("Insufficient opening debt")
            book["unassigned"] = inr(D(book["unassigned"])-value)
        a.update(name=cmd.category, funding=cmd.funding, original=inr(value), principal=inr(value),
                 tenure=cmd.tenure, remaining=cmd.tenure, emi=inr(emi(value, cmd.annual, cmd.tenure)))
    else:
        if not cmd.name.strip() or not D(cmd.limit) or D(cmd.percent)>100 or not (D(cmd.percent) or D(cmd.floor)):
            raise ValueError("Invalid limit or minimum")
        a.update(name=cmd.name, limit=cmd.limit, percent=cmd.percent, floor=cmd.floor,
                 carried="0.00", principal="0.00")
    book["accounts"].append(a)
    return a


def summarize(book, closing=False):
    warnings = []
    for a in book["accounts"]:
        outstanding = debt_of(a)
        due = total(a["dues"], "amount")
        if not ZERO <= due <= outstanding or min(D(a["principal"]),D(a["interest"])) < 0:
            raise ValueError("Invalid liability allocation")
        a.update(due=inr(due), outstanding=inr(outstanding))
        if a["kind"] == "card":
            limit = D(a["limit"])
            used = rounded(100*outstanding/limit)
            a.update(available=inr(max(ZERO,limit-outstanding)), utilization=str(used))
            if outstanding > limit:
                warnings.append(f"{a['name']} exceeds limit {limit} by {outstanding-limit} INR. Purchases blocked.")
            if 100*outstanding >= 75*limit:
                warnings.append(f"{a['name']} utilization {used}% meets the illustrative 75% threshold.")
        elif not outstanding:
            a.update(status="closed", remaining=0)
        if due:
            kind = "card minimum" if a["kind"] == "card" else "installment"
            warnings.append(f"{a['name']} missed {kind}. Unpaid dues {due} INR exceed zero.")
    principal = D(book["unassigned"]) + total(book["accounts"],"principal")
    accrued = total(book["accounts"], "interest")
    dues = total(book["accounts"], "due")
    if closing:
        book["streak"] = book["streak"]+1 if dues else 0
    if dues:
        warnings.append(f"Required debt payment shortfall {dues} INR. Scheduled savings blocked.")
        if book["streak"] >= 2:
            warnings.append(f"Unpaid dues for {book['streak']} consecutive closes (threshold 2).")
    book.update(principal=inr(principal), interest=inr(accrued), liabilities=inr(principal+accrued),
                dues=inr(dues), warnings=warnings)


def verify(book, money):
    if (D(book["principal"]) != -balance(money,"principal") or
            D(book["interest"]) != -balance(money,"interest_payable")):
        raise ValueError("Ledger liabilities differ")


def record(book, a, period, kind, amount, **extra):
    book["activity"].append(dict(sequence=len(book["activity"]), contract=a["id"], name=a["name"], period=period,
                                 kind=kind, amount=inr(amount), **extra))


def pay(book, a, period, value, post, source, automatic):
    if not ZERO < value <= debt_of(a):
        raise ValueError("Invalid payment")
    cost = min(D(a["interest"]),value)
    principal = value-cost
    post("interest_payment",source,cost)
    post("principal_repayment",source,principal)
    a.update(interest=inr(D(a["interest"])-cost), principal=inr(D(a["principal"])-principal))
    if a["kind"] == "card":
        a["carried"] = inr(max(ZERO,D(a["carried"])-principal))
    left = value
    for due in a["dues"]:
        part = min(D(due["amount"]),left)
        left -= part
        due["amount"] = inr(D(due["amount"])-part)
    a["dues"] = [d for d in a["dues"] if D(d["amount"])]
    record(book,a,period,"repayment",value,interest=inr(cost),principal=inr(principal),automatic=automatic)
    if a["kind"] == "loan" and not a["dues"] and a["remaining"] and D(a["principal"]):
        # Retain the installment and bring the last due date forward after a prepayment.
        if not automatic:
            a["remaining"] = len(projection(a["principal"],a["annual"],a["remaining"],a["emi"])["schedule"])


def manual(header, previous, cmd):
    if ("debt" not in previous or previous["state"] not in ("running","paused") or not cmd.confirmed
            or previous["revision"] != cmd.revision or previous["ledger_cursor"] != cmd.ledger_cursor):
        raise ValueError("Invalid debt command")
    book = deepcopy(previous["debt"])
    entries = []
    period = previous["period"]+1
    bank = balance(previous,"available")

    def post(kind, source, amount):
        if amount:
            entries.append(Cash(key=uuid5(header["id"],f"{cmd.key}/{kind}"),kind=kind,
                                amount=inr(amount),tick=period-1,revision=cmd.ledger_cursor+len(entries)))

    if cmd.action in ("loan","card"):
        if "recovery" in previous and any(a["id"] == str(cmd.key) for a in book["accounts"]):
            raise ValueError("Duplicate contract")
        a = add(book,cmd.key,cmd,period)
        if cmd.action == "loan":
            if cmd.funding == "borrow":
                post("borrowing",a["id"],D(cmd.principal))
            record(book,a,period,cmd.funding,D(cmd.principal))
        else:
            record(book,a,period,"card opened",ZERO)
    else:
        a = account(book,cmd.contract)
        if cmd.action == "purchase":
            if (a["kind"] != "card" or not cmd.description.strip()
                    or not ZERO < D(cmd.amount) <= D(a["available"])):
                raise ValueError("Invalid card purchase")
            a["principal"] = inr(D(a["principal"])+D(cmd.amount))
            post("card_purchase",a["id"],D(cmd.amount))
            record(book,a,period,"purchase",D(cmd.amount),description=cmd.description)
        elif cmd.action == "close_card":
            if a["kind"] != "card" or debt_of(a):
                raise ValueError("Nonempty card")
            a["status"] = "closed"
            record(book,a,period,"card closed",ZERO)
        else:
            if (cmd.mode=="partial") != (cmd.amount is not None):
                raise ValueError("Choose a payment amount")
            value = debt_of(a) if cmd.mode=="full" else D(cmd.amount or a["due"])
            if value > bank or previous["arrears"]:
                raise ValueError("Essential priority or insufficient funds")
            pay(book,a,period,value,post,a["id"],False)
    summarize(book)
    return entries,book


def close(previous, money, plan):
    from app.engines.savings import reconcile
    entries,book = plan
    if money["ledger_cursor"] != previous["ledger_cursor"]+len(entries):
        raise ValueError("Debt cursor mismatch")
    verify(book,money)
    data = dict(previous, **money, debt=book, revision=previous["revision"]+1,
                movements=[], transactions=book["activity"][len(previous["debt"]["activity"]):],
                funds=deepcopy(previous["funds"]))
    reconcile(data,money)
    model = DebtMonthCheckpoint
    if "recovery" in data:
        from app.schemas.simulations import EventCheckpoint
        model = EventCheckpoint
    return model.model_validate(data).model_dump(mode="json")


def bill(book, month):
    period = month.plan.closing.completed_periods
    full = month.actual_days == month.full_days
    queue = []
    opening = D(book["interest"])
    for a in book["accounts"]:
        if a["status"] != "open" or a["start"] > period:
            continue
        card = a["kind"] == "card"
        base = D(a["carried"] if card else a["principal"])
        cost = interest(base,a["annual"],month.actual_days,month.full_days)
        month.post("interest_accrual",a["id"],cost)
        a["interest"] = inr(D(a["interest"])+cost)
        outstanding = debt_of(a)
        capacity = outstanding-total(a["dues"],"amount")
        due = ZERO
        if card:
            a["carried"] = a["principal"]
            if full:
                due = min(capacity,max(D(a["floor"]),rounded(outstanding*D(a["percent"])/100)))
        elif full:
            a["remaining"] = max(0,a["remaining"]-1)
            due = min(capacity,D(a["emi"])) if a["remaining"] else capacity
        if due:
            a["dues"].append(dict(period=period,amount=inr(due)))
        record(book,a,period,"statement",outstanding,interest=inr(cost),base=inr(base),new_due=inr(due),
               required=inr(total(a["dues"],"amount")))
        if a["automatic"]:
            queue.extend((d["period"],a["id"],D(d["amount"]),a) for d in a["dues"])
    paid = ZERO
    for due_period,key,value,a in sorted(queue):
        amount = min(value,month.available)
        if amount:
            pay(book,a,period,amount,month.post,f"{key}/{due_period}",True)
            paid += amount
    summarize(book,True)
    if D(book["interest"]) > opening:
        book["warnings"].append(f"Unpaid interest rose from {opening} to {book['interest']} INR.")
    return paid


def settle(setup, previous, month):
    from app.engines.expenses import settle as expenses
    book = deepcopy(previous["debt"])
    paid = ZERO
    def service():
        nonlocal paid
        paid = bill(book, month)
        return D(book["dues"]) > 0
    rows = expenses(setup, previous, month, service)
    return dict(rows, **metrics(book, paid))


def metrics(book, paid):
    activity = book["activity"]
    def amount(kind, field="amount"):
        return inr(total([r for r in activity if r["kind"]==kind],field))
    return dict(debt=book,financing=amount("borrow"),purchases=amount("purchase"),
                principal_paid=amount("repayment","principal"),interest_paid=amount("repayment","interest"),
                scheduled_paid=inr(paid),accrued=amount("statement","interest"))

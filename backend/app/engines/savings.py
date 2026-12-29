"""Virtual cash buckets, verified earmarks and deterministic transfer instructions."""
from copy import deepcopy
from decimal import Decimal
from uuid import uuid5

from app.engines import budgets
from app.engines.monthly import balance, inr
from app.engines.planning import two_places
from app.schemas.ledger import CashTransfer
from app.schemas.simulations import SavingsCheckpoint

ZERO = Decimal("0.00")
EMPTY = dict(emergency="0.00", goals="0.00", savings="0.00")


def initial(header):
    names = header["setup"]["goals"] + [g["name"] for g in (header.get("plan") or {}).get("goals", [])]
    return dict(suggestions=list(dict.fromkeys(names)), movements=[],
                funds=dict(emergency=dict(target="0.00", balance="0.00", monthly="0.00"),
                           months=None, goals=[], general="0.00", unallocated="0.00",
                           manual=EMPTY.copy(), withdrawals="0.00"))


def refresh(funds, today, bank, reserved, principal):
    emergency = funds["emergency"]
    for item in [emergency, *funds["goals"]]:
        target, value = Decimal(item["target"]), Decimal(item["balance"])
        if not ZERO <= value <= target:
            raise ValueError("Outside target")
        item.update(remaining=inr(target-value), progress=two_places(100*value/target) if target else None)
        if item is not emergency:
            if item["status"] != "archived":
                if target == value:
                    item["status"] = "completed"
                elif item["status"] == "completed":
                    item["status"] = "active"
            item["overdue"] = bool(item["deadline"] and item["deadline"] < today
                                   and item["status"] in ("active", "paused"))
    earmarked = sum((Decimal(g["balance"]) for g in funds["goals"]), ZERO)
    savings = earmarked + Decimal(funds["unallocated"])
    settled = bank + reserved + savings + Decimal(emergency["balance"])
    funds.update(bank=inr(bank), reserved=inr(reserved), earmarked=inr(earmarked),
                 savings=inr(savings), settled=inr(settled), net_worth=inr(settled+principal))


def reconcile(data, money):
    funds = data["funds"]
    refresh(funds, data["current_date"], balance(money, "available"), balance(money, "held"),
            balance(money, "principal") + balance(money, "interest_payable"))
    if (Decimal(funds["savings"]) != balance(money, "savings") or
            Decimal(funds["emergency"]["balance"]) != balance(money, "emergency")):
        raise ValueError("Savings allocation mismatch")


def configure(data, command):
    funds = data["funds"]
    if command.action == "reserve_plan":
        if (command.target is None) == (command.months is None):
            raise ValueError("Choose exactly one reserve target")
        target = (Decimal(data["assumptions"]["essential"]) * command.months
                  if command.months else Decimal(command.target))
        funds.update(months=command.months, general=command.general)
        funds["emergency"].update(target=inr(target), monthly=command.monthly)
        return
    goals = funds["goals"]
    old = next((g for g in goals if g["id"] == str(command.goal_id)), None)
    if (not command.name.strip() or not Decimal(command.target) or
            (command.goal_id and (not old or old["status"] == "archived"))):
        raise ValueError("Invalid goal")
    if not old:
        if len(goals) >= 20 or command.status == "archived":
            raise ValueError("Invalid new goal")
        old = dict(id=str(command.key), balance="0.00", created_revision=data["revision"],
                   created_date=data["current_date"])
        goals.append(old)
    if command.status == "archived" and Decimal(old["balance"]):
        raise ValueError("Withdraw funds before archiving")
    old.update(command.model_dump(mode="json", include={"name","priority","target","deadline","monthly","status"}))


def movement(bucket, goal, amount, direction, key, period, today, revision, automatic):
    destination = "emergency" if bucket == "emergency" else "savings"
    source = "available"
    if direction == "withdraw":
        destination, source = source, destination
    entry = CashTransfer(kind="cash_transfer", source=source, destination=destination, amount=inr(amount),
                         revision=revision, tick=period if automatic else period-1, key=key)
    row = dict(posting=str(key), bucket=bucket, goal_id=goal["id"] if goal else None,
               label=goal["name"] if goal else bucket, amount=entry.amount, period=period,
               direction=direction, date=today, automatic=automatic)
    return entry, row


def manual(header, previous, command):
    if (not command.confirmed or "funds" not in previous or previous["state"] not in ("running", "paused")
            or command.revision != previous["revision"] or command.ledger_cursor != previous["ledger_cursor"]):
        raise ValueError("Invalid transfer context")
    funds = deepcopy(previous["funds"])
    goal = next((g for g in funds["goals"] if g["id"] == str(command.goal_id)), None)
    if (command.bucket == "goals") != bool(command.goal_id) or (
            command.goal_id and (not goal or goal["status"] == "archived")):
        raise ValueError("Invalid goal reference")
    amount = Decimal(command.amount)
    deposit = command.direction == "deposit"
    if not amount or (deposit and (previous["arrears"] or amount > Decimal(funds["bank"]))):
        raise ValueError("Unavailable funds or essential arrears")
    target = goal or (funds["emergency"] if command.bucket == "emergency" else funds)
    field = "unallocated" if target is funds else "balance"
    value = Decimal(target[field]) + (amount if deposit else -amount)
    if value < 0 or (target is not funds and value > Decimal(target["target"])):
        raise ValueError("Outside bucket balance or target")
    target[field] = inr(value)
    if deposit:
        totals = funds["manual"]
        totals[command.bucket] = inr(Decimal(totals[command.bucket])+amount)
    else:
        funds["withdrawals"] = inr(Decimal(funds["withdrawals"])+amount)
    entry, row = movement(command.bucket, goal, amount, command.direction, uuid5(header["id"], str(command.key)),
                          previous["period"]+1, previous["current_date"], command.ledger_cursor, False)
    return entry, row, funds


def close_manual(previous, money, plan):
    entry, row, funds = plan
    if money["ledger_cursor"] != previous["ledger_cursor"] + 1:
        raise ValueError("Missing transfer")
    data = dict(previous, **money, movements=[row], funds=funds, revision=previous["revision"]+1)
    reconcile(data, money)
    if funds["settled"] != previous["funds"]["settled"]:
        raise ValueError("Transfer changed total assets")
    model = SavingsCheckpoint
    if "debt" in data:
        from app.schemas.simulations import DebtMonthCheckpoint
        data["transactions"] = []
        model = DebtMonthCheckpoint
        if "recovery" in data:
            from app.schemas.simulations import EventCheckpoint
            model = EventCheckpoint
    return model.model_validate(data).model_dump(mode="json")


def schedule(previous, month, receipt):
    funds = deepcopy(previous["funds"])
    transfers = {k: Decimal(v) for k, v in funds["manual"].items()}
    manual_total = sum(transfers.values(), ZERO)
    blocked = Decimal(receipt["outstanding"]) or Decimal(receipt.get("debt", {}).get("dues", "0"))
    surplus = Decimal(receipt.get("cash_surplus", receipt["net"]))
    available = ZERO if blocked else min(month.available, max(ZERO, surplus))
    rows = []
    ordered = sorted(funds["goals"], key=lambda g: (g["priority"], g["id"]))
    requests = [("emergency", funds["emergency"])]
    requests.extend(("goals", goal) for goal in ordered if goal["status"] == "active")
    requests.append(("savings", None))
    for bucket, item in requests:
        if not available:
            break
        requested = month.payable(item["monthly"] if item else funds["general"])
        amount = min(available, requested, Decimal(item["remaining"]) if item else available)
        if not amount:
            continue
        goal = item if bucket == "goals" else None
        key = uuid5(month.plan.session_id, f"{receipt['period']}/save/{goal['id'] if goal else bucket}")
        entry, row = movement(bucket, goal, amount, "deposit", key, receipt["period"], receipt["end"],
                              month.plan.ledger_cursor + len(month.entries), True)
        rows.append(row)
        month.entries.append(entry)
        if item:
            item["balance"] = inr(Decimal(item["balance"])+amount)
        else:
            funds["unallocated"] = inr(Decimal(funds["unallocated"])+amount)
        transfers[bucket] += amount
        available -= amount
        month.available -= amount
    receipt.update(closing=inr(month.available), movements=rows, manual_savings=inr(manual_total),
                   scheduled_savings=inr(sum(transfers.values(), ZERO)-manual_total), withdrawals=funds["withdrawals"])
    funds.update(manual=EMPTY.copy(), withdrawals="0.00")
    liability = -Decimal(receipt["debt"]["liabilities"]) if "debt" in receipt else balance(previous,"principal")
    refresh(funds, receipt["end"], month.available, balance(previous,"held"), liability)
    change = Decimal(receipt["net"]) - Decimal(receipt.get("scheduled_paid", "0"))
    change += Decimal(receipt.get("event_financing", "0"))
    if Decimal(funds["settled"]) != Decimal(receipt.get("settlement_opening", previous["funds"]["settled"])) + change:
        raise ValueError("Unreconciled monthly assets")
    receipt.update(funds=funds, budget=budgets.compare(previous["budget"], month, receipt, transfers))

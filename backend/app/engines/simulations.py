"""Versioned simulation lifecycle and checkpoint reconstruction."""
import json
from copy import deepcopy
from decimal import Decimal
from hashlib import sha256

from numpy.random import PCG64

from app.engines import budgets, clock, debt, events, expenses, ledger, monthly, quotes, savings
from app.engines.ledger_adapters import lines
from app.schemas.simulations import EventCheckpoint, Resolve, DebtMonthCheckpoint, BudgetCheckpoint, Checkpoint, ClockCheckpoint, MonthlyCheckpoint, SavingsCheckpoint

LEGACY = dict(engine="life-session-v1", rules="lifecycle-v1", snapshot="checkpoint-v1",
                ledger=ledger.VERSION, dataset=quotes.VERSION, algorithm="PCG64")
CALENDAR = dict(LEGACY, engine="life-session-v2", rules="calendar-v1", snapshot="checkpoint-v2",
                clock=clock.CLOCK, inflation=clock.INFLATION, annual_percent=clock.ANNUAL_PERCENT)
CASHFLOW = dict(CALENDAR, engine="life-session-v3", rules="cash-basis-v1", snapshot="checkpoint-v3")
BUDGET = dict(CALENDAR, engine="life-session-v4", rules="budget-v1", snapshot="checkpoint-v4")
SAVINGS = dict(CALENDAR, engine="life-session-v5", rules="savings-v1", snapshot="checkpoint-v5")
VERSIONS = dict(CALENDAR, engine="life-session-v6", rules="servicing-v1", snapshot="checkpoint-v6",
                debt="debt-v1", posting="liabilities-v1", utilization="75", repeated="2")
EVENTS = dict(VERSIONS, engine="life-session-v7", rules="recovery-v1", snapshot="checkpoint-v7",
              catalog="events-v1", draws="pcg64-word-v1")
def compatible(base):
    return dict(base,engine="life-session-v8",snapshot="checkpoint-v8",ledger="ledger-life-v2",
                dataset="fictional-inr-v1",generator="cycle-v1",calendar="fictional-ist-v1",
                catalogue="catalogue-v1",investment="reference-v1",pricing="published-v1",
                settlement="immediate-v1",fees="zero-v1",basis="fifo-v1",units="edu-v1")


INVEST, INVEST_EVENTS = compatible(VERSIONS), compatible(EVENTS)
def automatic(base):
    return dict(base, engine="life-session-v9", snapshot="checkpoint-v9",
                automatic="automatic-v1", mandate="sip-monthly-v1")


AUTO, AUTO_EVENTS = automatic(INVEST), automatic(INVEST_EVENTS)
TRANSITIONS = {
    ("created", "prepare"): "ready",
    ("ready", "start"): "running",
    ("running", "pause"): "paused",
    ("paused", "resume"): "running",
    ("running", "require"): "decision_required",
    ("decision_required", "choose"): "paused",
    ("running", "complete"): "completed",
    **{(state, "archive"): "archived" for state in ("created", "ready", "paused", "completed")},
}


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def random_state(seed):
    # Opening state consumes no draws. Store wide integers as strings for browser safety.
    rng = PCG64(int(seed, 16)).state
    return {k: str(v) for k, v in {**rng["state"], "has_uint32": rng["has_uint32"],
                                  "uinteger": rng["uinteger"]}.items()}


def financial(state):
    return dict(ledger_cursor=len(state.entries), balances=lines(state.balances),
                reservations=[dict(id=str(key), commodity=unit, remaining=format(amount, "f"))
                              for key, (unit, amount) in sorted(state.holds.items()) if amount])


def resolve(previous, decision_id, choice):
    pending = previous["pending_decision"]
    if not pending or str(decision_id) != pending["id"] or choice not in pending["options"]:
        raise ValueError("Unavailable decision or option")
    return dict(state="paused", pending_decision=None, decisions={**previous["decisions"], pending["id"]: choice})


def calculate(header, previous, revision, cursor):
    if header["versions"] not in (CASHFLOW, BUDGET, SAVINGS, VERSIONS, EVENTS, INVEST, INVEST_EVENTS, AUTO, AUTO_EVENTS) or previous["versions"] != header["versions"]:
        raise ValueError("Create a new monthly session")
    model = BudgetCheckpoint if "budget" in previous else MonthlyCheckpoint
    if "funds" in previous:
        model = SavingsCheckpoint
    settlement = expenses.settle
    if "debt" in previous:
        model = DebtMonthCheckpoint
        settlement = debt.settle
    if "recovery" in previous:
        model = EventCheckpoint
    month, receipt = monthly.process(header, previous, revision, cursor, settlement, model)
    if "debt" in previous:
        receipt["cash_surplus"] = monthly.inr(Decimal(receipt["net"]) - Decimal(receipt["principal_paid"])
                                             - Decimal(receipt["interest_paid"]))
    if "recovery" in previous:
        events.generate(previous,month,receipt)
    elif "funds" in previous:
        savings.schedule(previous, month, receipt)
    elif "budget" in previous:
        receipt["budget"] = budgets.compare(previous["budget"], month, receipt)
    return month, receipt


def close_month(previous, command, money, plan):
    month, receipt = plan
    if (month.plan.expected_revision != command.revision or command.ledger_cursor != previous["ledger_cursor"]
            or money["ledger_cursor"] != command.ledger_cursor + len(month.entries)
            or monthly.balance(money, "available") != Decimal(receipt["closing"])):
        raise ValueError("Month does not match ledger")
    if receipt.get("stage"):
        return events.pause(previous,money,receipt)
    closing = month.plan.closing
    data = {**previous, **money, "revision": command.revision + 1,
            "state": "running" if closing.remaining_periods else "completed",
            "current_date": closing.current_date, "clock": closing, "period": receipt["period"],
            "month": receipt, "arrears": list(expenses.outstanding(receipt)),
            "cumulative_income": receipt["cumulative_income"]}
    model = BudgetCheckpoint if "budget" in previous else MonthlyCheckpoint
    if "funds" in previous:
        model = SavingsCheckpoint
        data.update(funds=deepcopy(receipt["funds"]), movements=receipt["movements"],
                    current_date=closing.current_date.isoformat())
        savings.reconcile(data, money)
        if data["funds"] != receipt["funds"]:
            raise ValueError("Savings receipt differs from ledger")
    if "debt" in previous:
        model = DebtMonthCheckpoint
        debt.verify(receipt["debt"],money)
        data.update(debt=dict(receipt["debt"], activity=[]),
                    transactions=receipt["debt"]["activity"][len(previous["debt"]["activity"]):])
    if "recovery" in previous:
        model = EventCheckpoint
        event = receipt["event"]
        data.update(pending=None,pending_decision=None,recovery=receipt["recovery"],
                    random_state=event["next_state"],reduced_period=receipt["period"]+1
                    if event["code"]=="interruption" else None)
        if isinstance(command,Resolve):
            data["decisions"] = {**previous["decisions"],event["id"]:command.choice}
    return model.model_validate(data).model_dump(mode="json")


def project(header, command, money, previous=None, origin=None):
    if previous is None:
        if command.action in ("create","create_events","create_invest","create_invest_events","create_invest_auto","create_invest_auto_events") and not header["parent_id"]:
            if (command.start_date, command.profile_id, command.profile_version) != (
                    header["start_date"], header["profile_id"], header["profile_version"]):
                raise ValueError("Mismatched profile inputs")
            data = dict(state="created", current_date=header["start_date"], period=0, decisions={},
                        pending_decision=None, obligations=[], random_state=random_state(header["seed"]))
            if header["versions"] not in (LEGACY, CALENDAR):
                if header["versions"] != CASHFLOW:
                    data["budget"] = budgets.initial(header)
                if header["versions"] not in (CASHFLOW, BUDGET):
                    data.update(savings.initial(header))
                    if header["versions"] != SAVINGS:
                        data["debt"] = debt.initial(header["setup"])
                        debt.summarize(data["debt"])
                        if header["versions"] in (EVENTS, INVEST_EVENTS, AUTO_EVENTS):
                            data.update(pending=None,recovery=[],reduced_period=None)
                data.update(schedule=[], income_type="other", cumulative_income="0.00", month=None, arrears=[],
                            assumptions={k: header["setup"][k] for k in ("income", "essential", "discretionary", "debt")})
        elif command.action == "fork" and origin:
            if (command.checkpoint, command.decision_id, command.alternative) != (
                    header["fork_checkpoint"], header["original_decision"], header["alternative"]):
                raise ValueError("Mismatched fork")
            if any(origin[k] != v for k, v in money.items()):
                raise ValueError("Fork journal differs")
            data = {**origin, **resolve(origin, command.decision_id, command.alternative)}
        else:
            raise ValueError("Invalid opening")
        data.update(revision=0, profile_id=header["profile_id"], profile_version=header["profile_version"],
                    book_id=header["book_id"], versions=header["versions"], seed=header["seed"])
    else:
        if previous.get("pending"):
            raise ValueError("Resolve the event first")
        target = TRANSITIONS.get((previous["state"], command.action))
        if (command.action == "configure" and header["versions"] in (CASHFLOW, BUDGET, SAVINGS, VERSIONS, EVENTS, INVEST, INVEST_EVENTS, AUTO, AUTO_EVENTS)
                and previous["state"] in ("created", "ready")):
            target = previous["state"]
        if command.action == "budget" and "budget" in previous and previous["state"] in (
                "created", "ready", "running", "paused"):
            target = previous["state"]
        if command.action in ("goal", "reserve_plan") and "funds" in previous and previous["state"] in (
                "created", "ready", "running", "paused"):
            target = previous["state"]
        if not target or command.revision != previous["revision"]:
            raise ValueError("Stale revision or invalid transition")
        data = dict(previous, state=target, revision=command.revision + 1)
        if "funds" in data:
            data.update(funds=deepcopy(previous["funds"]), movements=[])
        if command.action in ("goal", "reserve_plan"):
            savings.configure(data, command)
        elif command.action == "budget":
            budgets.update(data, command)
        elif command.action == "configure":
            expenses.configure(header["setup"], data, command)
        elif command.action == "require":
            if str(command.decision.id) in previous["decisions"]:
                raise ValueError("Already decided")
            data.update(pending_decision=command.decision, obligations=command.obligations)
        elif command.action == "choose":
            data.update(resolve(previous, command.decision_id, command.choice))
        elif previous["pending_decision"]:
            raise ValueError("Decision required")
    if header["versions"] == LEGACY:
        return Checkpoint.model_validate({**data, **money}).model_dump(mode="json")
    if header["versions"] not in (CALENDAR, CASHFLOW, BUDGET, SAVINGS, VERSIONS, EVENTS, INVEST, INVEST_EVENTS, AUTO, AUTO_EVENTS):
        raise ValueError("Unsupported version")
    # Lifecycle commands never move time.
    expected = clock.calendar_at(header["start_date"], header["setup"]["duration_days"], data["period"])
    if data["state"] == "completed" and expected.remaining_periods:
        raise ValueError("Monthly processing incomplete")
    if previous or origin:
        if (data.get("clock") != expected.model_dump(mode="json")
                or data["current_date"] != expected.current_date.isoformat()):
            raise ValueError("Clock does not match frozen inputs")
    model = ClockCheckpoint if header["versions"] == CALENDAR else MonthlyCheckpoint
    if "budget" in data:
        model = BudgetCheckpoint
    if "funds" in data:
        if origin and previous is None:
            data.update(funds=deepcopy(origin["funds"]), movements=[])
        savings.reconcile(data, money)
        model = SavingsCheckpoint
    if "debt" in data:
        data["transactions"] = []
        debt.verify(data["debt"],money)
        model = DebtMonthCheckpoint
    if "recovery" in data:
        model = EventCheckpoint
    return model.model_validate({**data, **money, "clock": expected}).model_dump(mode="json")


def digest(header, previous_digest, command, snapshot, journal_digest):
    return fingerprint(dict(session=str(header["id"]), setup=header["setup"], previous=previous_digest,
                            command=command.model_dump(mode="json"), snapshot=snapshot, journal=journal_digest))

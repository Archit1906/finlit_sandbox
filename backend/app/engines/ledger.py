"""Signed amounts, debit positive. No database, clock or user permissions here."""
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_EVEN, localcontext
from uuid import UUID

from app.engines import quotes
from app.schemas.ledger import Adjustment, Cash, CashTransfer, Instruction, Release, Reserve, Trade

VERSION = "ledger-inr-v1"
LIMIT = Decimal("1000000000000000000")
ZERO = Decimal(0)
CENT = Decimal("0.01")
MARKET = {row[0]: market for market, rows in quotes.CATALOG.items() for row in rows}
CASH = {
    "opening": ("equity", "available"),
    "opening_debt": ("principal", "equity"),
    "income": ("income", "available"),
    "essential_expense": ("available", "essential_expense"),
    "discretionary_expense": ("available", "discretionary_expense"),
    "savings_contribution": ("available", "savings"),
    "transfer": ("savings", "available"),
    "borrowing": ("principal", "available"),
    "principal_repayment": ("available", "principal"),
    "interest": ("available", "interest"),
    "card_purchase": ("principal", "credit_expense"),
    "interest_accrual": ("interest_payable", "interest"),
    "interest_payment": ("available", "interest_payable"),
    "fee": ("available", "fee"),
    "insurance_premium": ("available", "insurance_premium"),
    "insurance_settlement": ("insurance_settlement", "available"),
    "refund": ("refund", "available"),
}
Balances = dict[tuple[str, str], Decimal]


def places(unit):
    if unit == "INR":
        return 2
    if unit not in MARKET:
        raise ValueError("Unknown commodity")
    return 0 if MARKET[unit] == "stocks" else 8


def checked(value, unit):
    if (not isinstance(value, Decimal) or not value.is_finite() or
            value.copy_abs() >= LIMIT or -value.as_tuple().exponent > places(unit)):
        raise ValueError("Invalid precision or ledger overflow")
    return value


def positive(raw, unit):
    if not isinstance(raw, str):
        raise ValueError("Use decimal strings")
    value = checked(Decimal(raw), unit)
    if value <= ZERO:
        raise ValueError("Expected a positive amount")
    return value


def consideration(quantity, price):
    with localcontext() as ctx:
        ctx.prec = 64
        total = (quantity * price).quantize(CENT, rounding=ROUND_HALF_EVEN)
        if not total:
            raise ValueError("Trade below one paise")
        return checked(total, "INR")


def transfer(unit, source, target, value):
    if value <= ZERO or source == target:
        raise ValueError("Invalid transfer")
    return {(unit, source): value.copy_negate(), (unit, target): value}


def apply(balances, legs):
    updated = balances.copy()
    sums = {}
    with localcontext() as ctx:
        ctx.prec = 64
        for (unit, account), delta in legs.items():
            checked(delta, unit)
            sums[unit] = sums.get(unit, ZERO) + delta
            value = checked(updated.get((unit, account), ZERO) + delta, unit)
            if account in ("available", "savings", "held", "investments", "emergency", "investment_cash") and value < 0:
                raise ValueError("Insufficient funds or units")
            if account in ("principal", "interest_payable") and value > 0:
                raise ValueError("Principal repayment exceeds liability")
            updated[unit, account] = value
    if any(sums.values()):
        raise ValueError("Unbalanced commodity")
    return updated


@dataclass(frozen=True)
class Entry:
    command: Instruction
    legs: Balances
    hold: UUID | None = None


@dataclass
class State:
    purpose: str
    balances: Balances = field(default_factory=dict)
    holds: dict[UUID, tuple[str, Decimal]] = field(default_factory=dict)
    entries: list[Entry] = field(default_factory=list)
    reversed: set[int] = field(default_factory=set)
    used_depth: dict[tuple[int, str, str], Decimal] = field(default_factory=dict)

    def check_unit(self, unit):
        places(unit)
        if unit != "INR" and self.purpose not in ("life", "branch", MARKET[unit]):
            raise ValueError("Commodity outside book")

    def build(self, cmd):
        if isinstance(cmd, CashTransfer):
            if self.purpose not in ("life", "branch"):
                raise ValueError("Integrated account required")
            return Entry(cmd, transfer("INR", cmd.source, cmd.destination, positive(cmd.amount, "INR")))
        if isinstance(cmd, Cash):
            if cmd.kind == "opening_debt" and self.entries and (
                    len(self.entries) != 1 or self.entries[0].command.kind != "opening"):
                raise ValueError("Debt must be part of initialization")
            if cmd.kind == "opening" and self.entries:
                raise ValueError("Opening must be first")
            if self.purpose in ("stocks", "crypto") and cmd.kind not in ("opening", "fee", "refund"):
                raise ValueError("Life command outside life book")
            return Entry(cmd, transfer("INR", *CASH[cmd.kind], positive(cmd.amount, "INR")))
        if isinstance(cmd, Reserve):
            self.check_unit(cmd.commodity)
            if cmd.key in self.holds:
                raise ValueError("Reservation already exists")
            value = positive(cmd.amount, cmd.commodity)
            return Entry(cmd, transfer(cmd.commodity, "available", "held", value), cmd.key)
        if isinstance(cmd, Adjustment):
            if cmd.target > len(self.entries) or cmd.target in self.reversed:
                raise ValueError("Missing or reversed target")
            original = self.entries[cmd.target - 1]
            if isinstance(original.command, (Reserve, Release, Adjustment)) or not cmd.reason.strip():
                raise ValueError("Use reservation operations or reverse an original transaction")
            return Entry(cmd, {k: v.copy_negate() for k, v in original.legs.items()}, original.hold)
        if cmd.reservation not in self.holds:
            raise ValueError("Unknown reservation")
        unit, remaining = self.holds[cmd.reservation]
        if isinstance(cmd, Release):
            value = positive(cmd.amount, unit)
            return Entry(cmd, transfer(unit, "held", "available", value), cmd.reservation)
        if not isinstance(cmd, Trade) or cmd.commodity == "INR":
            raise ValueError("Invalid trade")
        self.check_unit(cmd.commodity)
        buy = cmd.kind == "purchase"
        if unit != ("INR" if buy else cmd.commodity):
            raise ValueError("Wrong reserved commodity")
        quantity = positive(cmd.quantity, cmd.commodity)
        price = positive(cmd.price, "INR")
        # This contract records an already-authorized fill, never matches an order.
        observation = quotes.quote(MARKET[cmd.commodity], cmd.commodity, cmd.tick)
        used = self.used_depth.get((cmd.tick, cmd.commodity, cmd.kind), ZERO)
        if (cmd.tick < quotes.START or price != Decimal(observation["ask" if buy else "bid"])
                or used + quantity > Decimal(observation["depth"])):
            raise ValueError("Price or quantity outside pinned execution quote")
        total = consideration(quantity, price)
        paid, received = (total, quantity) if buy else (quantity, total)
        if paid > remaining:
            raise ValueError("Insufficient reservation")
        legs = transfer(unit, "held", "venue", paid)
        legs.update(transfer(cmd.commodity if buy else "INR", "venue", "available", received))
        return Entry(cmd, legs, cmd.reservation)

    def post(self, cmd):
        if cmd.revision != len(self.entries) or (self.entries and cmd.tick < self.entries[-1].command.tick):
            raise ValueError("Stale revision or time")
        with localcontext() as ctx:
            ctx.prec = 64
            entry = self.build(cmd)
            updated = apply(self.balances, entry.legs)
            if entry.hold is not None:
                unit, delta = next((u, v) for (u, a), v in entry.legs.items() if a == "held")
                remaining = self.holds.get(entry.hold, (unit, ZERO))[1] + delta
                if remaining < ZERO:
                    raise ValueError("Insufficient reservation")
                self.holds[entry.hold] = unit, remaining
            if isinstance(cmd, Adjustment):
                self.reversed.add(cmd.target)
            if isinstance(cmd, Trade):
                key = cmd.tick, cmd.commodity, cmd.kind
                self.used_depth[key] = self.used_depth.get(key, ZERO) + Decimal(cmd.quantity)
            self.balances = updated
            self.entries.append(entry)
            return entry

    def valuation(self, tick):
        # A mark is a point-in-time view, never a journal command.
        if self.entries and tick < self.entries[-1].command.tick:
            raise ValueError("Replay to the requested cursor before marking")
        with localcontext() as ctx:
            ctx.prec = 64
            worth = sum((self.balances.get(("INR", a), ZERO)
                         for a in ("available", "held", "savings", "emergency", "investment_cash", "principal", "interest_payable")), ZERO)
            marks = []
            for unit in sorted({u for u, _ in self.balances} - {"INR"}):
                quantity = sum((self.balances.get((unit, a), ZERO) for a in ("available", "held")), ZERO)
                if not quantity:
                    continue
                if not quotes.START <= tick <= quotes.END:
                    return dict(status="unavailable", worth=None, marks=[])
                row = quotes.quote(MARKET[unit], unit, tick)
                value = checked((quantity * Decimal(row["price"])).quantize(CENT, ROUND_HALF_EVEN), "INR")
                worth += value
                marks.append(dict(commodity=unit, quantity=format(quantity, "f"), price=row["price"],
                                  value=str(value), time=row["time"], dataset=quotes.VERSION))
            return dict(status="valued", worth=quotes.money(checked(worth, "INR")), marks=marks)

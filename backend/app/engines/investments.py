"""FIFO journal projection. No commands here are registered with ledger-inr-v1."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal as D, ROUND_HALF_EVEN, localcontext
from uuid import UUID

from app.engines.ledger import CENT, LIMIT, transfer
from app.schemas.investments import ASSETS, Entry, Position


@dataclass(frozen=True)
class Lot:
    acquisition: UUID
    acquired: date
    quantity: D
    basis: D


def fifo(lots, quantity):
    remaining, consumed = [], D(0)
    for lot in lots:
        take = min(quantity, lot.quantity)
        if take == lot.quantity:
            consumed += lot.basis
        else:
            allocated = (lot.basis * take / lot.quantity).quantize(CENT, rounding=ROUND_HALF_EVEN)
            consumed += allocated
            remaining.append(Lot(lot.acquisition, lot.acquired, lot.quantity-take, lot.basis-allocated))
        quantity -= take
    if quantity:
        raise ValueError("Insufficient lots")
    return remaining, consumed


# Proposed account names are local to the fixture. No change to ledger commodity permissions.
CASH = {
    "fund": ("available","investment_cash"), "withdraw": ("investment_cash","available"),
    "hold_cash": ("investment_cash","investment_reserved"),
    "release_cash": ("investment_reserved","investment_cash"),
    "acquire": ("investment_reserved","venue"), "dispose": ("venue","settlement_claim"),
    "settle": ("settlement_claim","investment_cash"),
    "fee": ("investment_cash","fee"), "income": ("investment_income","investment_cash"),
}
UNITS = {
    "acquire": ("venue","available"), "hold_units": ("available","reserved"),
    "release_units": ("reserved","available"), "dispose": ("reserved","venue"),
}


def draft(e):
    legs = {}
    if e.kind in CASH:
        legs.update(transfer("INR", *CASH[e.kind], D(e.amount)))
    if e.kind in UNITS:
        legs.update(transfer(e.instrument, *UNITS[e.kind], D(e.quantity)))
    return legs


class Projection:
    def __init__(self, account, book, opening_bank):
        self.account, self.book = account, book
        self.balances = {("INR","available"):opening_bank}
        self.lots, self.holds, self.claims, self.realized = {}, {}, {}, {}
        self.receipts = {}

    def amount(self, unit, name):
        return self.balances.get((unit,name), D(0))

    def positions(self, *, validate_only=False):
        result = []
        for key, lots in self.lots.items():
            free, held = self.amount(key,"available"), self.amount(key,"reserved")
            if sum((lot.quantity for lot in lots),D(0)) != free+held:
                raise ValueError("Unreconciled lots")
            if lots:
                cost = sum(lot.basis for lot in lots)
                if cost >= LIMIT or free+held >= LIMIT:
                    raise ValueError("Position overflow")
                if validate_only:
                    continue
                result.append(Position(instrument=key, category=ASSETS[key].category,
                                       quantity=str(free+held), available=str(free), reserved=str(held),
                                       basis=f"{cost:.2f}", lots=[lot.acquisition for lot in lots]))
        return result

    def reconcile(self):
        self.positions(validate_only=True)
        for unit in ("INR", *ASSETS):
            held = sum(v for k,v in self.holds.values() if k == unit)
            if held != self.amount(unit,"investment_reserved" if unit=="INR" else "reserved"):
                raise ValueError("Unreconciled holds")
        if sum(self.claims.values()) != self.amount("INR","settlement_claim"):
            raise ValueError("Unreconciled claims")

    def _apply(self, e: Entry):
        if (e.account_id,e.book_id) != (self.account,self.book):
            raise ValueError("Wrong account")
        if e.request_id in self.receipts:
            if e != self.receipts[e.request_id]:
                raise ValueError("Conflicting retry")
            return
        if self.receipts:
            prior = self.receipts[next(reversed(self.receipts))]
            if e.cursor <= prior.cursor or e.effective < prior.effective:
                raise ValueError("Invalid posting order")
        key = e.instrument
        qty, cash = D(e.quantity or "0"), D(e.amount or "0")
        if e.kind in ("hold_cash","hold_units"):
            self.holds[e.request_id] = (key or "INR",qty or cash)
        elif e.kind == "settle":
            if self.claims.pop(e.related,None) != cash:
                raise ValueError("Wrong settlement claim")
        elif e.related:
            expected = ("INR",cash) if e.kind in ("acquire","release_cash") else (key,qty)
            if self.holds.pop(e.related,None) != expected:
                raise ValueError("Wrong reservation")
        if e.kind == "acquire":
            self.lots.setdefault(key,[]).append(Lot(e.request_id,e.effective,qty,cash))
        if e.kind == "dispose":
            remaining, basis = fifo(self.lots.get(key,()),qty)
            self.lots[key] = remaining
            self.realized[e.request_id] = cash-basis
            self.claims[e.request_id] = cash
        for pair, delta in draft(e).items():
            total = self.amount(*pair)+delta
            if abs(total)>=LIMIT or (pair[1] not in ("venue","investment_income") and total<0):
                raise ValueError("Insufficient balance or overflow")
            self.balances[pair] = total
        self.receipts[e.request_id] = e
        self.reconcile()


def replay(account, book, entries, opening_bank=D(0)):
    if (not isinstance(opening_bank,D) or not opening_bank.is_finite() or not 0<=opening_bank<LIMIT
            or opening_bank.as_tuple().exponent < -2):
        raise ValueError("Invalid opening cash")
    with localcontext() as ctx:
        ctx.prec = 64
        ctx.rounding = ROUND_HALF_EVEN
        state = Projection(account,book,opening_bank)
        for entry in entries:
            state._apply(entry)
        return state

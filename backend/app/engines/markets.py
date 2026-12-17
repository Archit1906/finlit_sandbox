"""Deterministic paper execution. All balances are derived from transfers."""
from decimal import Decimal as D, ROUND_DOWN
from app.engines.equities import research
from app.engines.performance import performance
from app.engines.spot import spot_metrics

from app.engines.quotes import CATALOG, END, START, VERSION, money, published, quote, stamp

ZERO = D(0)
SEED = D("100000.00")


def units(value):
    return format(value, "f")


class Book:
    def __init__(self, market):
        self.market = market
        self.step = D("1") if market == "stocks" else D("0.00000001")
        self.balances = {}
        self.postings = []
        self.reset()

    def transfer(self, asset, source, target, amount):
        if amount < 0:
            raise ValueError("Negative transfer.")
        if not amount:
            return
        for account, delta in ((source, -amount), (target, amount)):
            key = (asset, account)
            self.balances[key] = self.balances.get(key, ZERO) + delta
            if account != "venue" and self.balances[key] < 0:
                raise ValueError(f"Insufficient available {asset}.")
        self.postings.append([asset, source, target, units(amount)])

    def balance(self, asset, bucket="free"):
        return self.balances.get((asset, bucket), ZERO)

    def reset(self):
        for (asset, account), value in list(self.balances.items()):
            if account != "venue":
                self.transfer(asset, account, "venue", value)
        self.transfer("INR", "venue", "free", SEED)
        self.tick = START
        self.orders, self.fills, self.notes = [], [], []
        self.watch = [r[0] for r in CATALOG[self.market][:3]]
        self.used = {}

    def depth(self, row, side):
        return D(row["depth"]) - self.used.get((row["symbol"], side), ZERO)

    def reserve(self, order, release=False):
        source, target = ("held", "free") if release else ("free", "held")
        asset = "INR" if order["side"] == "Buy" else order["symbol"]
        self.transfer(asset, source, target, D(order["reserved"]))

    def match(self, order):
        symbol, side = order["symbol"], order["side"]
        buy = side == "Buy"
        row = quote(self.market, symbol, self.tick)
        price = D(row["ask" if buy else "bid"])
        limit = D(order["price"])
        left = D(order["remaining"])
        if (buy and price > limit) or (not buy and price < limit):
            return
        size = min(left, self.depth(row, side))
        total = D(money(size * price))
        if not size or not total:
            if order["kind"] == "Market":
                raise ValueError("No executable depth or amount below one paise.")
            return
        residual = left - size
        cancel = order["kind"] == "Market" and residual > 0
        hold = ZERO if cancel else D(money(residual * limit)) if buy else residual
        if buy and total + hold > D(order["reserved"]):
            return
        self.reserve(order, release=True)
        source, target = ("free", "venue") if buy else ("venue", "free")
        self.transfer("INR", source, target, total)
        self.transfer(symbol, target, source, size)
        self.used[symbol, side] = self.used.get((symbol, side), ZERO) + size
        self.fills.append(dict(order=order["id"], symbol=symbol, side=side, quantity=units(size),
                               price=money(price), total=money(total), time=row["time"]))
        order.update(remaining=units(residual), reserved=units(hold),
                     status="Executed" if not residual else "Partial · remainder cancelled" if cancel else "Partial")
        self.reserve(order)

    def submit(self, cmd, revision):
        if self.tick == END:
            raise ValueError("Replay finished. Reset to start another exercise.")
        row = quote(self.market, cmd.symbol, self.tick)
        price = D(cmd.limit if cmd.kind == "Limit" else row["ask" if cmd.side == "Buy" else "bid"])
        size = D(cmd.quantity)
        if price <= 0 or size <= 0:
            raise ValueError("Enter a positive price and quantity.")
        if cmd.mode == "INR":
            if self.market != "crypto" or size.as_tuple().exponent < -2:
                raise ValueError("Use INR to paise for crypto only.")
            size = (size / price).quantize(self.step, rounding=ROUND_DOWN)
        if size % self.step or not D(money(size * price)):
            raise ValueError("Use whole shares or a crypto amount worth at least one paise.")
        reserve = money(size * price) if cmd.side == "Buy" else units(size)
        order = dict(id=revision, symbol=cmd.symbol, side=cmd.side, kind=cmd.kind,
                     quantity=units(size), remaining=units(size), price=money(price),
                     reserved=reserve, status="Pending", time=row["time"])
        self.reserve(order)
        self.orders.append(order)
        self.match(order)
        fill = self.fills[-1] if self.fills and self.fills[-1]["order"] == revision else None
        return dict(**order, fee="0.00", total=money(size * price), fill=fill)

    def apply(self, cmd, revision):
        self.postings = []
        if cmd.action in ("submit", "preview"):
            return self.submit(cmd, revision)
        if cmd.action == "advance":
            if self.tick >= END:
                raise ValueError("End of the published exercise.")
            self.tick += 1
            self.used = {}
            for order in self.orders:
                if order["status"] in ("Pending", "Partial"):
                    self.match(order)
        elif cmd.action == "cancel":
            order = next((o for o in self.orders if o["id"] == cmd.order), None)
            if not order or order["status"] not in ("Pending", "Partial"):
                raise ValueError("This order is no longer open.")
            self.reserve(order, release=True)
            order.update(status="Cancelled", reserved="0")
        elif cmd.action == "reset":
            self.reset()
        else:
            quote(self.market, cmd.symbol, self.tick)
            if cmd.action == "watch":
                if cmd.symbol in self.watch:
                    self.watch.remove(cmd.symbol)
                else:
                    self.watch.append(cmd.symbol)
            elif cmd.note.strip():
                self.notes.append(dict(id=revision, symbol=cmd.symbol, time=stamp(self.market, self.tick),
                                       note=cmd.note.strip()))
            else:
                raise ValueError("Enter a journal note.")

    def snapshot(self, revision):
        quotes = []
        cash, held = self.balance("INR"), self.balance("INR", "held")
        equity = cash + held
        for symbol, *_ in CATALOG[self.market]:
            row = published(self.market, symbol, self.tick)
            free, reserved = self.balance(symbol), self.balance(symbol, "held")
            value = D(money((free + reserved) * D(row["price"])))
            equity += value
            row.update(free=units(free), held=units(reserved), value=money(value),
                       askSize=units(self.depth(row, "Buy")), bidSize=units(self.depth(row, "Sell")))
            quotes.append(row)
        analysis = research(quotes, self.tick) if self.market == "stocks" else None
        scenario = spot_metrics(quotes, self.tick, equity) if self.market == "crypto" else None
        totals = performance(quotes, self.fills)
        if D(totals["realized"]) + D(totals["unrealized"]) != equity - SEED:
            raise ValueError("Performance reconciliation failed")
        return dict(market=self.market, version=VERSION, revision=revision, research=analysis, **totals,
                    time=stamp(self.market, self.tick), end=self.tick == END, scenario=scenario,
                    cash=money(cash), held=money(held), equity=money(equity),
                    change=money(equity - SEED), quotes=quotes, watch=self.watch,
                    orders=self.orders[::-1], fills=self.fills[::-1], notes=self.notes[::-1])

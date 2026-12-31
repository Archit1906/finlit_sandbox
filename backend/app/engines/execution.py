"""Only compatible timeline services may issue these postings."""
from copy import deepcopy
from datetime import date, datetime, time
from decimal import Decimal as D, ROUND_DOWN, localcontext
from uuid import uuid5

from app.engines import investments, ledger, market_data, savings
from app.engines.monthly import balance, inr
from app.engines.simulations import fingerprint
from app.schemas.execution import Posting, Quote
from app.schemas.investments import ASSETS, Entry

REGISTRY = {k.upper(): ASSETS[k].precision for k in ("edu-001","edu-002","edu-003","edu-006")}


class Book(ledger.State):
    def places(self, unit):
        return REGISTRY[unit] if unit in REGISTRY else ledger.places(unit)

    def post(self, cmd):
        if not isinstance(cmd, Posting):
            return super().post(cmd)
        e = Entry.model_validate_json(cmd.record)
        if (self.purpose!="life" or cmd.revision!=len(self.entries) or cmd.key!=e.request_id
                or e.cursor!=cmd.revision+1 or self.entries and cmd.tick<self.entries[-1].command.tick):
            raise ValueError("Invalid posting sequence")
        legs = {(u.upper(),a):v for (u,a),v in investments.draft(e).items()}
        with localcontext() as ctx:
            ctx.prec = 64
            updated = self.balances.copy()
            sums = {}
            for pair, delta in legs.items():
                unit, name = pair
                if unit!="INR" and unit not in REGISTRY:
                    raise ValueError("Unsupported unit")
                value = updated.get(pair,D(0))+delta
                if (abs(value)>=ledger.LIMIT or -value.as_tuple().exponent>self.places(unit)
                        or name!="venue" and value<0):
                    raise ValueError("Insufficient cash or units")
                sums[unit] = sums.get(unit,D(0))+delta
                updated[pair] = value
            if any(sums.values()):
                raise ValueError("Unbalanced investment")
        self.balances = updated
        entry = ledger.Entry(cmd,legs)
        self.entries.append(entry)
        return entry


def reference(key, day):
    return market_data.published_reference(key, datetime.combine(day, time.min, market_data.IST))


def trade(key, day, amount, quantity, sell):
    if key.upper() not in REGISTRY or (amount is None)==(quantity is None) or sell and amount:
        raise ValueError("Enter one supported quantity or purchase amount.")
    point = reference(key,day)
    if not point:
        raise ValueError("No eligible published observation.")
    item, price = ASSETS[key], D(point.value)
    with localcontext() as ctx:
        ctx.prec = 64
        units = D(quantity) if quantity else (D(amount)/price).quantize(D(item.increment), rounding=ROUND_DOWN)
        if not 0<units<ledger.LIMIT or -units.as_tuple().exponent>item.precision:
            raise ValueError("Check quantity increment and available precision.")
        total = ledger.consideration(units,price)
        if not sell and item.minimum and D(amount or total)<D(item.minimum):
            raise ValueError("Fund order minimum is ₹500.")
        return dict(instrument=key, quantity=format(units,"f"), amount=inr(total),
                    unspent=inr(D(amount)-total) if amount else None,
                    observation=point.model_dump(mode="json"))


class Context:
    def __init__(self, header):
        self.header = header
        self.state = investments.Projection(uuid5(header["id"],"investment-v1"),header["book_id"],D(0))
        self.active = False
        self.history = []
        self.mandates = {}

    def order(self, s, cmd, *, automatic=False):
        if cmd.operation == "sip_process" and automatic != ("automatic" in self.header["versions"]):
            raise ValueError("The session owns installment processing.")
        if (s["state"] not in ("running","paused") or s.get("pending")
                or cmd.revision!=s["revision"] or cmd.ledger_cursor!=s["ledger_cursor"]):
            raise ValueError("Session changed or investment actions are blocked.")
        day = date.fromisoformat(s["current_date"])
        op = cmd.operation
        if (op=="activate")==self.active:
            raise ValueError("Check investment account activation.")
        terms = dict(operation=op, date=day.isoformat(), policy="reference-v1", catalogue="catalogue-v1",
                     mode="synthetic", settlement="immediate", fees="0.00", revision=s["revision"]+1)
        records = []
        def add(kind, amount=None, units=None, related=None):
            record = Entry(account_id=self.state.account, book_id=self.state.book,
                           cursor=cmd.ledger_cursor+len(records)+1,kind=kind,
                           request_id=uuid5(cmd.key,kind),effective=day,amount=amount,
                           quantity=units,instrument=terms.get("instrument") if units else None,
                           related=related)
            records.append(record)
            return record.request_id

        self.state.balances["INR","available"] = balance(s,"available")
        if cmd.action=="sip":
            from app.engines import sip
            terms.update(sip.prepare(self,s,cmd,day,trade,automatic))
        elif op in ("fund","withdraw","activate"):
            if cmd.instrument or cmd.quantity or (cmd.amount is None)!=(op=="activate"):
                raise ValueError("Check cash amount.")
            if cmd.amount:
                if op=="fund" and (s["arrears"] or D(s["debt"]["dues"]) or D(cmd.amount)>balance(s,"available")):
                    raise ValueError("Insufficient bank cash or unpaid essentials or debt dues.")
                terms.update(amount=inr(D(cmd.amount)))
                add(op,terms["amount"])
        else:
            if not cmd.instrument:
                raise ValueError("Select an instrument.")
            terms.update(trade(cmd.instrument,day,cmd.amount,cmd.quantity,op=="redeem"))
        if op in ("buy","redeem") or terms.get("outcome")=="executed":
            total,units = terms["amount"],terms["quantity"]
            if op!="redeem":
                hold = add("hold_cash",total)
                add("acquire",total,units,hold)
            else:
                hold = add("hold_units",units=units)
                sale = add("dispose",total,units,hold)
                add("settle",total,related=sale)
        with localcontext() as ctx:
            ctx.prec=64
            for record in records:
                self.state._apply(record)
            if op=="redeem":
                terms.update(realized=inr(self.state.realized[sale]),basis=inr(D(total)-self.state.realized[sale]))
        proof = fingerprint([str(self.header["id"]),cmd.model_dump(mode="json",exclude={"proof","confirmed"}),terms])
        postings = [Posting(key=e.request_id,revision=e.cursor-1,tick=s["period"],
                            record=e.model_dump_json(),evidence=proof) for e in records]
        self.active=True
        self.history.append(dict(terms, request=str(cmd.key)))
        return Quote(proof=proof,terms=terms),postings

    def confirmed(self,s,cmd):
        quote, postings = self.order(s,cmd)
        if not cmd.confirmed or quote.proof!=cmd.proof:
            raise ValueError("Preview changed. Review again.")
        return postings

    def check(self, money):
        values = {(r["commodity"],r["account"]):D(r["amount"]) for r in money["balances"]}
        expected = {(unit.upper(),account):value for (unit,account),value in self.state.balances.items()
                    if unit!="INR" or account in ("investment_cash","investment_reserved","settlement_claim")}
        actual = {pair:v for pair,v in values.items()
                  if pair[0]!="INR" or pair[1] in ("investment_cash","investment_reserved","settlement_claim")}
        if actual != expected or self.state.holds or self.state.claims:
            raise ValueError("Investment projection differs from ledger")


def close(previous, money):
    data = dict(previous, **money, funds=deepcopy(previous["funds"]), revision=previous["revision"]+1,
                transactions=[],movements=[])
    savings.reconcile(data,money)
    return data

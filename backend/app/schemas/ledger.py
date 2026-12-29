"""Internal command contracts. Callers supply no ownership or posting accounts."""
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, StringConstraints, TypeAdapter, model_validator

from app.schemas.planning import Input

Purpose = Literal["life", "branch", "stocks", "crypto"]
Money = Annotated[str, StringConstraints(strict=True, pattern=r"^[0-9]{1,18}(\.[0-9]{1,2})?$")]
Units = Annotated[str, StringConstraints(strict=True, pattern=r"^[0-9]{1,18}(\.[0-9]{1,8})?$")]
Symbol = Annotated[str, StringConstraints(strict=True, pattern=r"^[A-Z][A-Z0-9-]{0,31}$")]
Cursor = Annotated[int, Field(strict=True, ge=0, le=9223372036854775806)]


class BookSpec(Input):
    id: UUID
    purpose: Purpose
    parent_id: UUID | None = None
    fork_revision: Cursor | None = None

    @model_validator(mode="after")
    def provenance(self):
        if self.purpose == "branch":
            if not self.parent_id or self.parent_id == self.id or not self.fork_revision:
                raise ValueError("Branch requires a parent and a positive cursor")
        elif self.parent_id is not None or self.fork_revision is not None:
            raise ValueError("Only branches have parents")
        return self


class Command(Input):
    key: UUID
    revision: Cursor
    tick: Cursor


class Cash(Command):
    kind: Literal["opening", "income", "essential_expense", "discretionary_expense",
                  "transfer", "savings_contribution", "borrowing", "principal_repayment",
                  "interest", "fee", "insurance_premium", "insurance_settlement", "refund", "opening_debt",
                  "card_purchase", "interest_accrual", "interest_payment"]
    amount: Money


CashBucket = Literal["available", "savings", "emergency", "investment_cash"]


class CashTransfer(Command):
    kind: Literal["cash_transfer"]
    source: CashBucket
    destination: CashBucket
    amount: Money


class Reserve(Command):
    kind: Literal["reserve"]
    commodity: Symbol
    amount: Units


class Release(Command):
    kind: Literal["release"]
    reservation: UUID
    amount: Units


class Trade(Command):
    kind: Literal["purchase", "sale"]
    reservation: UUID
    commodity: Symbol
    quantity: Units
    price: Money


class Adjustment(Command):
    kind: Literal["adjustment"]
    target: Annotated[int, Field(strict=True, ge=1, le=9223372036854775807)]
    reason: str = Field(max_length=240, pattern=r"\S")


Instruction = Annotated[Cash | CashTransfer | Reserve | Release | Trade | Adjustment, Field(discriminator="kind")]
parse = TypeAdapter(Instruction)


class Line(Input):
    commodity: str
    account: str
    amount: str


class Event(Input):
    revision: int
    request_id: UUID | None
    kind: str
    time: str
    postings: list[Line]


class JournalView(Input):
    id: UUID
    purpose: Purpose
    parent_id: UUID | None
    fork_revision: int | None
    source_version: str
    ledger_version: str
    currency: Literal["INR"]
    revision: int
    balances: list[Line]
    worth: str
    journal: list[Event]

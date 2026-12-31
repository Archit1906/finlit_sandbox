from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.ledger import Command, Cursor, Money, Units
from app.schemas.planning import Input


class Order(Input):
    action: Literal["invest"]
    key: UUID
    revision: Cursor
    ledger_cursor: Cursor
    operation: Literal["activate","fund","withdraw","buy","redeem"]
    instrument: Literal["edu-001","edu-002","edu-003","edu-006"] | None = None
    amount: Money | None = None
    quantity: Units | None = None


class Confirm(Order):
    proof: str = Field(pattern="^[a-f0-9]{64}$")
    confirmed: bool = Field(strict=True)


class Posting(Command):
    kind: Literal["investment"] = "investment"
    record: str
    evidence: str


class Quote(Input):
    proof: str
    terms: dict

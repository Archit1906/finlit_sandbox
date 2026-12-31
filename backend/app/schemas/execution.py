from datetime import date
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


class Sip(Input):
    action: Literal["sip"]
    key: UUID
    revision: Cursor
    ledger_cursor: Cursor
    operation: Literal["sip_create","sip_modify","sip_pause","sip_resume","sip_cancel","sip_process"]
    mandate: UUID | None = None
    occurrence: UUID | None = None
    start: date | None = None
    end: date | None = None
    maximum: int | None = Field(None,strict=True,ge=1,le=1201)
    amount: Money | None = None


class SipConfirm(Sip):
    proof: str = Field(pattern="^[a-f0-9]{64}$")
    confirmed: bool = Field(strict=True)

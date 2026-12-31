"""Dormant portfolio contracts. No user-facing order command."""
from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.repositories.catalogue import V1

ASSETS = {i.id:i for i in V1}


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    account_id: UUID
    book_id: UUID
    cursor: int = Field(gt=0, le=9223372036854775807)
    request_id: UUID
    effective: date
    kind: Literal["fund","withdraw","hold_cash","release_cash","acquire","hold_units",
                  "release_units","dispose","settle","fee","income"]
    instrument: str | None = None
    quantity: str | None = Field(None, pattern=r"^(0|[1-9][0-9]{0,17})(\.[0-9]{1,3})?$")
    amount: str | None = Field(None, pattern=r"^(0|[1-9][0-9]{0,17})(\.[0-9]{1,2})?$")
    related: UUID | None = None

    @model_validator(mode="after")
    def validate_terms(self):
        from decimal import Decimal
        units = self.kind in {"acquire","hold_units","release_units","dispose"}
        cash = self.kind not in {"hold_units","release_units"}
        linked = self.kind in {"release_cash","acquire","release_units","dispose","settle"}
        if (units != (self.instrument is not None) or units != (self.quantity is not None)
                or cash != (self.amount is not None) or linked != (self.related is not None)):
            raise ValueError("Invalid investment event shape")
        if units:
            item = ASSETS.get(self.instrument)
            q = Decimal(self.quantity)
            if not item or q <= 0 or -q.as_tuple().exponent > item.precision:
                raise ValueError("Invalid quantity")
        if cash and Decimal(self.amount) <= 0:
            raise ValueError("Invalid cash")
        return self


class Position(BaseModel):
    instrument: str
    category: str
    quantity: str
    available: str
    reserved: str
    basis: str
    lots: list[UUID]


class Portfolio(BaseModel):
    simulation: UUID
    book: UUID
    engine: str
    revision: int
    cursor: int
    account: UUID | None
    status: Literal["unsupported", "uninitialized", "fixture","active"]
    execution: bool = False
    receipts: list[dict] = []
    mandates: list[dict] = []
    session_date: str | None = None
    running: bool = False
    valuation: None = None
    investment_cash: str | None
    reserved_cash: str | None
    pending: str | None
    positions: list[Position]
    transactions: list[Entry]
    more: bool

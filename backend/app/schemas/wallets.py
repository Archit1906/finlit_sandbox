from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.ledger import Cursor, Event, Money
from app.schemas.markets import Market
from app.schemas.planning import Input

OptionalKind = Literal["savings", "emergency", "investment_cash", "integrated_stocks", "integrated_crypto"]
Kind = Literal["bank", "liability"] | OptionalKind


class Open(Input):
    key: UUID
    profile_id: UUID
    profile_version: int = Field(strict=True, ge=1, le=2147483647)


class Change(Input):
    key: UUID
    version: Cursor
    revision: Cursor


class Create(Change):
    action: Literal["create"]
    kind: OptionalKind


class Manage(Change):
    action: Literal["select", "archive", "restore"]
    account_id: UUID


class Transfer(Change):
    action: Literal["transfer"]
    source: UUID
    destination: UUID
    amount: Money


class Receipt(Input):
    book_id: UUID
    version: int
    revision: int


class Reference(Receipt):
    profile_id: UUID
    profile_version: int


class Position(Input):
    commodity: str
    quantity: str
    available: str
    reserved: str
    price: str
    value: str
    time: str
    dataset: str


class Summary(Input):
    available_cash: str
    settled_cash: str
    reserved_cash: str
    savings: str
    emergency_reserves: str
    investment_cash: str
    investment_holdings: str
    outstanding_liabilities: str
    net_worth: str


class Account(Input):
    id: UUID
    kind: Kind
    selected: bool
    archived: bool
    settled: str
    available: str
    reserved: str
    outstanding: str
    positions: list[Position]
    trading: Literal["unavailable"] | None


class Wallet(Reference):
    context: Literal["integrated_virtual"]
    currency: Literal["INR"]
    accounts: list[Account]
    summary: Summary


class Practice(Input):
    book_id: UUID
    market: Market
    context: Literal["independent_virtual"]
    currency: Literal["INR"]
    revision: int
    as_of: str
    positions: list[Position]
    summary: Summary
    journal: list[Event]


class Movement(Input):
    revision: int
    kind: str
    recorded_at: datetime
    tick: int
    request_id: UUID
    postings: list[tuple[str, str, str]]


class Overview(Input):
    wallet: Wallet | None
    recent: list[Movement]

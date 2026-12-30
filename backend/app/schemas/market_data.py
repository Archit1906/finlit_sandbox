"""Immutable market data v1. No account state or external I/O."""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import AwareDatetime, Field, model_validator

from app.schemas.catalogue import Amount, Frozen, Text


class Calendar(Frozen):
    version: Literal["fictional-ist-v1"] = "fictional-ist-v1"
    zone: Literal["Asia/Kolkata"] = "Asia/Kolkata"
    holidays: tuple[date, ...] = ()


class Manifest(Frozen):
    version: Text
    source: Text
    licence: Text
    mode: Literal["synthetic", "historical"]
    catalogue: Literal["catalogue-v1"] = "catalogue-v1"
    pricing: Literal["published-v1"] = "published-v1"
    calendar: Calendar = Calendar()
    first: date
    last: date
    instruments: tuple[str, ...]

    @model_validator(mode="after")
    def coverage(self):
        if not date(1900,1,1) <= self.first <= self.last <= date(2299,12,31):
            raise ValueError("Outside calendar")
        if not self.instruments or len(set(self.instruments)) != len(self.instruments):
            raise ValueError("Invalid universe")
        return self


class Bar(Frozen):
    open: Amount
    high: Amount
    low: Amount
    volume: int = Field(ge=0)


class Observation(Frozen):
    instrument: Text
    kind: Literal["close", "NAV", "offer", "clean price", "per gram"]
    effective: AwareDatetime
    published: AwareDatetime
    source: Text
    dataset: Text
    currency: Literal["INR"] = "INR"
    value: Amount
    terms: str | None = None
    bar: Bar | None = None
    revision: Text
    replaces: Text | None = None
    provenance: Text
    checksum: str = Field(pattern="^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def validate_prices(self):
        value = Decimal(self.value)
        if value <= 0 or self.published < self.effective:
            raise ValueError("Invalid price or publication")
        if self.bar:
            low, high = Decimal(self.bar.low), Decimal(self.bar.high)
            if (self.kind != "close" or not 0 < low <= value <= high
                    or not low <= Decimal(self.bar.open) <= high):
                raise ValueError("Inconsistent OHLCV")
        return self


class Series(Frozen):
    instrument: str
    manifest: Manifest
    cutoff: datetime
    status: Literal["available", "outside coverage", "missing observation",
                    "closed", "awaiting publication"]
    latest: Observation | None
    observations: tuple[Observation, ...]
    gaps: tuple[date, ...]


class Modes(Frozen):
    synthetic: Manifest
    historical: Literal["No licensed dataset installed"] = "No licensed dataset installed"
    max_days: int = 90

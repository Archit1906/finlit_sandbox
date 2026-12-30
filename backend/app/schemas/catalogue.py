"""Catalogue v1. Descriptive terms only. No price or execution model."""
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Category = Literal["Stocks", "Mutual funds", "ETFs", "Fixed deposits", "Bonds", "Gold-linked"]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]
Amount = Annotated[str, Field(pattern=r"^(0|[1-9][0-9]{0,17})\.[0-9]{2}$")]


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", validate_default=True, strict=True)


class Instrument(Frozen):
    id: str = Field(pattern=r"^edu-[0-9]{3}$")
    symbol: str = Field(pattern=r"^SIM-[A-Z]{3,10}$")
    name: Text
    description: Text
    subcategory: Text
    version: Literal["catalogue-v1"] = "catalogue-v1"
    currency: Literal["INR"] = "INR"
    status: Literal["Educational only"] = "Educational only"
    mode: Literal["Synthetic"] = "Synthetic"
    market_data: Literal["Unavailable"] = "Unavailable"
    settlement: Literal["disabled-v1"] = "disabled-v1"
    minimum: Amount | None = None
    precision: Literal[0] = 0
    increment: Literal["1"] = "1"

    @field_validator("minimum")
    @classmethod
    def positive(cls, value):
        if value is not None and Decimal(value) <= 0:
            raise ValueError("Expected positive paise amount")
        return value


class Stock(Instrument):
    category: Literal["Stocks"] = "Stocks"
    sector: Text
    industry: Text
    pricing: Literal["Exchange quote"] = "Exchange quote"
    unit: Literal["share"] = "share"
    methods: Literal["Whole shares"] = "Whole shares"
    risk: Literal["Company · one issuer drives price risk"] = "Company · one issuer drives price risk"
    minimum: None = None


class Fund(Instrument):
    category: Literal["Mutual funds"] = "Mutual funds"
    objective: Text
    pricing: Literal["NAV per unit"] = "NAV per unit"
    unit: Literal["fund unit"] = "fund unit"
    precision: Literal[3] = 3
    increment: Literal["0.001"] = "0.001"
    methods: Literal["SIP and lump sum"] = "SIP and lump sum"
    risk: Literal["Basket · underlying asset values can fall"] = "Basket · underlying asset values can fall"
    minimum: Literal["500.00"] = "500.00"


class ETF(Instrument):
    category: Literal["ETFs"] = "ETFs"
    objective: Text
    pricing: Literal["Exchange quote"] = "Exchange quote"
    unit: Literal["ETF unit"] = "ETF unit"
    methods: Literal["Whole units"] = "Whole units"
    risk: Literal["Tracking · quoted prices can diverge from the basket"] = "Tracking · quoted prices can diverge from the basket"
    minimum: None = None


class Deposit(Instrument):
    category: Literal["Fixed deposits"] = "Fixed deposits"
    pricing: Literal["Contract principal"] = "Contract principal"
    unit: Literal["contract"] = "contract"
    minimum: Literal["1000.00"] = "1000.00"
    interest: Literal["6% simple annual"] = "6% simple annual"
    maturity: Literal["12 months · principal and interest at maturity"] = "12 months · principal and interest at maturity"
    methods: Literal["Single deposit"] = "Single deposit"
    risk: Literal["Term · funds may be locked until maturity"] = "Term · funds may be locked until maturity"


class Bond(Instrument):
    category: Literal["Bonds"] = "Bonds"
    pricing: Literal["Face value"] = "Face value"
    unit: Literal["bond"] = "bond"
    minimum: Literal["1000.00"] = "1000.00"
    face_value: Literal["1000.00"] = "1000.00"
    coupon: Literal["7% annual"] = "7% annual"
    maturity: Literal["36 months"] = "36 months"
    methods: Literal["Whole denominations"] = "Whole denominations"
    risk: Literal["Credit · issuer payments may be missed"] = "Credit · issuer payments may be missed"


class Gold(Instrument):
    category: Literal["Gold-linked"] = "Gold-linked"
    pricing: Literal["Reference per gram"] = "Reference per gram"
    unit: Literal["gram"] = "gram"
    precision: Literal[3] = 3
    increment: Literal["0.001"] = "0.001"
    methods: Literal["Fractional grams"] = "Fractional grams"
    risk: Literal["Commodity · one reference price drives value"] = "Commodity · one reference price drives value"
    minimum: None = None


Revision = Annotated[Stock | Fund | ETF | Deposit | Bond | Gold, Field(discriminator="category")]


class Capabilities(Frozen):
    version: Literal["catalogue-v1"] = "catalogue-v1"
    categories: tuple[Category, ...]
    execution: Literal[False] = False
    market_data: Literal["Unavailable"] = "Unavailable"
    mode: Literal["Synthetic"] = "Synthetic"


class Page(Capabilities):
    items: tuple[Revision, ...]
    total: int
    offset: int
    limit: int

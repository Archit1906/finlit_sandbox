from typing import Literal
from uuid import UUID

from pydantic import Field

from app.schemas.planning import Input, Amount

Market = Literal["stocks", "crypto"]


class Command(Input):
    key: UUID
    revision: int = Field(ge=0, strict=True)
    action: Literal["preview", "submit", "advance", "cancel", "reset", "watch", "note"]
    symbol: str = Field(default="", max_length=16)
    side: Literal["Buy", "Sell"] = "Buy"
    kind: Literal["Market", "Limit"] = "Market"
    mode: Literal["Units", "INR"] = "Units"
    quantity: str = Field(default="0", pattern=r"^[0-9]{1,10}(\.[0-9]{1,8})?$")
    limit: Amount = "0"
    order: int = Field(default=0, ge=0, strict=True)
    note: str = Field(default="", max_length=400)

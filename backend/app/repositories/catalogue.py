"""Read-only release. Keep old releases intact when publishing another version."""
from dataclasses import dataclass
from typing import get_args

from app.schemas.catalogue import Bond, Capabilities, Category, Deposit, ETF, Fund, Gold, Revision, Stock

CAPABILITIES = Capabilities(categories=get_args(Category))
V1 = (
    Stock(id="edu-001", symbol="SIM-LOOM", name="Loomfin Textiles", subcategory="Equity",
          sector="Consumer goods", industry="Textiles",
          description="A fictional mill weaving fabric for local clothing makers."),
    Fund(id="edu-002", symbol="SIM-GROVE", name="Grovepath Blend", subcategory="Hybrid fund",
         objective="Combine shares and debt instruments in one pool.",
         description="A fictional pooled fund with units valued by net asset value (NAV)."),
    ETF(id="edu-003", symbol="SIM-ARC", name="Arcfield Index Basket", subcategory="Equity index",
        objective="Track a fictional basket of industrial companies.",
        description="An exchange-traded basket with a market quote separate from its underlying value."),
    Deposit(id="edu-004", symbol="SIM-HAVEN", name="Havenfold Term", subcategory="Fixed term",
            description="A fictional contract for a single deposit held for a stated term."),
    Bond(id="edu-005", symbol="SIM-SPAN", name="Spanleaf Transit Note", subcategory="Corporate debt",
         description="A fictional transit company borrows in fixed denominations."),
    Gold(id="edu-006", symbol="SIM-DUNE", name="Dunegrain Gold Link", subcategory="Gold tracker",
         description="A fictional tracker expressed in grams without physical delivery."),
)


@dataclass(frozen=True)
class Catalogue:
    revisions: tuple[Revision, ...]
    visible: frozenset[str]

    def __post_init__(self):
        ids = {item.id for item in self.revisions}
        if len(ids) != len(self.revisions) or len({i.symbol for i in self.revisions}) != len(ids):
            raise ValueError("Duplicate instrument ID or symbol")
        if not self.visible <= ids or any(i.version != CAPABILITIES.version for i in self.revisions):
            raise ValueError("Invalid release")

    def search(self, category: Category | None, q: str):
        term = q.strip().casefold()
        return tuple(i for i in self.revisions if i.id in self.visible
                     and (category is None or i.category == category)
                     and (term in i.name.casefold() or term in i.symbol.casefold()))


CURRENT = Catalogue(V1, frozenset(item.id for item in V1))

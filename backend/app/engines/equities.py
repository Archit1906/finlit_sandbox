"""Point-in-time fictional company profiles. All inputs belong to practice-inr-v1."""
from decimal import Decimal as D

from app.engines.quotes import money, stamp

# EPS, book value per share, share count in millions and annual dividend per share.
REPORTS = {
    "ARUN": ("32", "195", "40", "4"),
    "NAV": ("24", "260", "120", "3"),
    "PRISM": ("64", "480", "50", "12"),
    "ELM": ("19", "140", "80", "0"),
    "VISTA": ("15", "110", "70", "2"),
    "INK": ("47", "220", "30", "5"),
}
BULLETINS = [
    (0, "Six fictional companies open the July practice session."),
    (10, "Arun Systems introduces a new software division."),
    (14, "Prism Energy reports a maintenance delay at one facility."),
    (20, "Nav Bharat Bank publishes an expansion plan."),
]


def research(quotes, tick):
    for row in quotes:
        price = D(row["price"])
        eps, book, shares, dividend = map(D, REPORTS[row["symbol"]])
        row.update(eps=money(eps), pe=money(price / eps), pb=money(price / book),
                   cap=money(price * shares * 1000000), yieldPct=money(dividend * 100 / price))
    changes = [D(q["change"]) for q in quotes]
    return dict(index=money(1000 * (1 + sum(changes) / len(changes) / 100)),
                reportsAt=stamp("stocks", 0),
                news=[dict(time=stamp("stocks", i), text=text)
                      for i, text in reversed(BULLETINS) if i <= tick])

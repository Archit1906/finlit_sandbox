"""Synthetic supply fixtures are illustrative inputs, never network observations."""
from decimal import Decimal as D
from app.engines.quotes import money

# Illustrative circulating quantities only, in millions of units.
SUPPLY = {"BTC-INR": 18, "ETH-INR": 110, "SOL-INR": 400,
          "ADA-INR": 30000, "LTC-INR": 70, "DOGE-INR": 125000}


def spot_metrics(quotes, tick, equity):
    for row in quotes:
        supply = SUPPLY[row["symbol"]] * 1000000
        prices = [D(p["price"]) for p in row["points"]]
        peak, drawdown = prices[0], D(0)
        for price in prices:
            peak = max(peak, price)
            drawdown = max(drawdown, (peak - price) * 100 / peak)
        row.update(supply=str(supply), cap=money(supply * prices[-1]),
                   high=money(peak), low=money(min(prices)), drawdown=money(drawdown),
                   weight=money(D(row["value"]) * 100 / equity) if equity else None)
    if tick >= 20:
        return "Partial rebound"
    if tick >= 16:
        return "Weekend sell-off"
    return "Normal trading"

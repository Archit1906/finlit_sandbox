"""Fictional quote observations. No exchange, intrabar or live data."""
from datetime import datetime, timedelta
from decimal import Decimal as D, ROUND_HALF_EVEN

VERSION = "practice-inr-v1"
START = 12
END = 25
CENT = D("0.01")
# Code, display name, industry/network, reference INR, depth per side, spread, path
CATALOG = {
    "stocks": [
        ("ARUN", "Arun Systems", "Technology", "850", "25", "0.40", 0),
        ("NAV", "Nav Bharat Bank", "Banking", "440", "50", "0.20", 1),
        ("PRISM", "Prism Energy", "Energy", "1210", "20", "0.60", 2),
        ("ELM", "Elm Pharma", "Healthcare", "685", "35", "0.30", 3),
        ("VISTA", "Vista Finance", "Banking", "220", "75", "0.10", 4),
        ("INK", "Ink Logic", "Technology", "1760", "10", "0.80", 5),
    ],
    "crypto": [
        ("BTC-INR", "Bitcoin", "Bitcoin", "6000000", "0.01", "1200", 0),
        ("ETH-INR", "Ether", "Ethereum", "250000", "0.2", "100", 1),
        ("SOL-INR", "Solana", "Solana", "12000", "3", "8", 2),
        ("ADA-INR", "Cardano", "Cardano", "56", "500", "0.04", 3),
        ("LTC-INR", "Litecoin", "Litecoin", "7500", "4", "6", 4),
        ("DOGE-INR", "Dogecoin", "Dogecoin", "12", "2000", "0.02", 5),
    ],
}
# Explicit synthetic mid-price offsets in basis points, sampled once per tick.
PATH = (0, 23, 18, 51, 36, 29, 68, 52, 71, 99, 62, 81, 108, 49, 23, -35,
        -62, -20, 14, -10, 28, 45, 11, 65, 93, 127, 69, 48, 80, 32, -5, 18)


def money(value):
    return str(value.quantize(CENT, rounding=ROUND_HALF_EVEN))


def stamp(market, tick):
    if market == "stocks":
        # Single synthetic Wednesday session, 09:15 to 15:30 IST inclusive.
        moment = datetime(2026, 7, 1, 9, 15) + timedelta(minutes=15 * tick)
    else:
        moment = datetime(2026, 7, 3, 18) + timedelta(hours=tick)
    return moment.strftime("%d %b %Y %H:%M IST")


def quote(market, symbol, tick):
    instrument = next((row for row in CATALOG[market] if row[0] == symbol), None)
    if not instrument or not 0 <= tick <= END:
        raise ValueError("Unknown symbol or timestamp.")
    _, name, sector, base, depth, spread, path = instrument
    offset = PATH[tick + path] * (-1 if path % 2 else 1)
    if market == "crypto":
        offset = offset * 3 - (0 if tick < 16 else 1600 if tick < 20 else 800)
    mid = D(money(D(base) * (10000 + offset) / 10000))
    half = D(spread) / 2
    return dict(symbol=symbol, name=name, group=sector, price=money(mid),
                bid=money(mid - half), ask=money(mid + half), spread=spread,
                depth=depth, time=stamp(market, tick))


def published(market, symbol, tick):
    data = [quote(market, symbol, index) for index in range(tick + 1)]
    current = data[-1]
    current["change"] = money((D(current["price"]) / D(data[0]["price"]) - 1) * 100)
    points = []
    for i, row in enumerate(data):
        window = data[i - 4:i + 1] if i >= 4 else []
        average = money(sum(D(p["price"]) for p in window) / 5) if window else None
        points.append(dict(time=row["time"], price=row["price"], average=average))
    current["points"] = points
    return current

"""Evidence available at each journal revision. No inference from other books."""
from decimal import Decimal as D

from app.engines import life

VERSION = "health-v1"
WEIGHTS = (25, 20, 20, 15, 10, 10)


def score(balances, action):
    cash = D(balances["cash"])
    assets = cash + D(balances["investments"])
    debt = D(balances["debt"])
    liquidity = min(D(1), cash / life.BILL)
    leverage = max(D(0), (assets - debt) / assets) if assets else (D(0) if debt else None)
    resilience = None if action is None else D(int(action in ("savings", "sale")))
    fractions = (liquidity, leverage, None, None, resilience, None)
    coverage = sum(w for w, f in zip(WEIGHTS, fractions) if f is not None)
    points = [None if f is None else f * w for w, f in zip(WEIGHTS, fractions)]
    observed = sum(p for p in points if p is not None)
    return dict(score=life.amount(observed * 100 / coverage), coverage=coverage,
                points=[life.amount(p) if p is not None else None for p in points])


def analyze(entries):
    history = life.replay(entries)["history"]
    decision = None
    for index, event in enumerate(history):
        if event["action"] in life.METHODS:
            decision = index
        choice = history[decision]["action"] if decision is not None else None
        event.update(score(event["balances"], choice))
    alternatives = {}
    if decision is not None:
        prefix = life.replay(entries[:decision])
        for method, result in prefix["previews"].items():
            if result and method != history[decision]["action"]:
                alternatives[method] = dict(balances=result, **score(result, method))
    return dict(history=history, decision=decision, alternatives=alternatives,
                weights=WEIGHTS, version=VERSION, revision=len(history) - 1)

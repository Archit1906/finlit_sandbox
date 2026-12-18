"""Local, extractive mentor. Only authored text and replayed facts can reach answers."""
import re
from math import log, sqrt

from app.engines import academy, insights, life

EFFECT = {
    "savings": "Using savings reduced cash without adding debt.",
    "sale": "Selling investments preserved cash but reduced invested assets.",
    "credit": "Using the card preserved cash and added card debt.",
    "loan": "The loan preserved cash and added a repayment obligation.",
}
CHALLENGE = {
    "savings": "Try the cash goal calculator to estimate how long rebuilding the reserve would take.",
    "sale": "Review investment risk and compare the assets left after a sale with the cash option if available.",
    "credit": "Review credit cards and identify the interest rate needed to estimate a repayment cost.",
    "loan": "Review borrowing and list the fees and repayment dates needed to compare loan offers.",
}
COMPONENTS = ("Liquidity", "Debt", "Saving", "Diversification", "Resilience", "Fraud")


def evidence(entries):
    report = insights.analyze(entries)
    latest = report["history"][-1]
    decision = report["decision"]
    return dict(**latest, revision=report["revision"], version=life.VERSION,
                scoring=report["version"], weights=report["weights"],
                opening=report["history"][0]["balances"],
                complete=latest["date"] == life.DATES[-1],
                method=None if decision is None else report["history"][decision]["action"],
                alternatives=report["alternatives"])


def retrieve(words):
    # Inverse document frequency favors specific terms over shared ones.
    documents = {key: set(value[-1].split()) for key, value in academy.LESSONS.items()}

    def rank(key):
        terms = documents[key]
        return sum(log((1 + len(documents)) / sum(w in d for d in documents.values()))
                   for w in sorted(words & terms)) / sqrt(len(terms))

    best = max(documents, key=rank)
    return best if rank(best) > 0 else None


def review(context):
    method = context["method"]
    if not method:
        return "No payment decision has been recorded yet."
    balances = context["balances"]
    lines = [EFFECT[method], f'Cash is INR {balances["cash"]} and debt is INR {balances["debt"]}.',
             "One decision is insufficient to establish a habit."]
    for name, option in context["alternatives"].items():
        result = option["balances"]
        lines.append(f'With {name}, cash would be INR {result["cash"]}, debt INR {result["debt"]} '
                     f'and investments INR {result["investments"]}.')
    lines.append("Compare the remaining cash cushion with the cost of repayment. "
                 "This exercise models no interest or sale fees.")
    lines.append(CHALLENGE[method])
    return " ".join(lines)


def respond(question, level, context):
    words = set(re.findall("[a-z]+", question.lower()))
    if words & {"buy", "sell", "recommend", "trade", "execute", "password", "otp", "ignore"}:
        return dict(text="I can explain concepts and recorded outcomes only. Keep credentials private.", lesson=None)
    if words & {"score", "health", "coverage", "decision", "choice", "debrief", "payment", "outcome"}:
        if not context:
            answer = "Select a life exercise to review verified evidence."
        elif words & {"score", "health", "coverage"}:
            answer = (f'Health is {context["score"]}/100 using {context["coverage"]}/100 available weight. '
                      "The score divides earned points by observed weight and scales to 100. "
                      "Missing categories are unscored. Fraud practice stays separate. " +
                      ", ".join(f"{label} {p}/{weight}" for label, p, weight in
                                zip(COMPONENTS, context["points"], context["weights"]) if p is not None))
        else:
            answer = review(context)
        return dict(text=answer, lesson=None)
    lesson = retrieve(words)
    if not lesson:
        return dict(text="I couldn't match this to a verified lesson. Try liquidity, inflation or diversification.", lesson=None)
    _, principle, example, exercise, _ = academy.LESSONS[lesson]
    parts = [principle, example, exercise]
    if context and lesson in ("reserves", "debt"):
        field = "cash" if lesson == "reserves" else "debt"
        parts.insert(0, f'Your recorded {field} is INR {context["balances"][field]}.')
    return dict(text=" ".join(parts[:len(parts) - {"Beginner": 2, "Intermediate": 1, "Advanced": 0}[level]]),
                lesson=lesson)

"""Seeded nominal INR experiment, independent of the life and practice ledgers."""
from decimal import Decimal as D, ROUND_HALF_EVEN

import numpy as np

from app.engines.life import amount

PATHS = 1000
SEED = 1906
CENT = D("0.01")


def project(plan):
    mean = D(plan.annual) / 1200
    sigma = D(plan.volatility) / (D(100) * D(12).sqrt())
    initial = D(plan.initial)
    deposit = D(plan.monthly)
    goal = D(plan.target)
    cost = D(plan.expense)
    rng = np.random.Generator(np.random.PCG64(SEED))
    values = [initial] * PATHS
    baseline = values.copy()
    bands = []
    missed = 0
    for month in range(plan.months + 1):
        if month:
            for i, z in enumerate(rng.standard_normal(PATHS)):
                factor = max(D(0), 1 + mean + sigma * D(str(z)))
                value = (values[i] * factor).quantize(CENT, rounding=ROUND_HALF_EVEN) + deposit
                if month <= plan.when:
                    baseline[i] = value
                else:
                    baseline[i] = (baseline[i] * factor).quantize(CENT, rounding=ROUND_HALF_EVEN) + deposit
                if month == plan.when:
                    missed += int(value < cost)
                    value = max(D(0), value - cost)
                values[i] = value
        ordered = sorted(values)
        bands.append(dict(month=month, low=amount(ordered[99]), median=amount(ordered[499]),
                          high=amount(ordered[899]), sample=amount(values[0]),
                          baseline=amount(sorted(baseline)[499])))
    return dict(version="nominal-v1", seed=SEED, paths=PATHS, bands=bands, shortfalls=missed,
                hits=sum(v >= goal for v in values), baseHits=sum(v >= goal for v in baseline),
                probability=amount(D(sum(v >= goal for v in values)) * 100 / PATHS))

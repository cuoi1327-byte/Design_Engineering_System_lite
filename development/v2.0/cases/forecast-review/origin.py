"""Matched-target rolling origins for the offline report and workflow."""
from decimal import Decimal as D

METHODS = ("Last observed", "Three-month mean", "Seasonal lag")


def evaluate(values, horizon, first=24, last=48):
    """Keep target months fixed and train only through each forecast origin."""
    if not 1 <= horizon <= 12 or not 12 <= first < last <= len(values):
        raise ValueError("Invalid horizon or holdout range")
    if any(type(value) is not int or value < 0 for value in values):
        raise ValueError("Require one non-negative integer count per month")
    rows = []
    for target in range(first, last):
        origin = target - horizon
        if origin < 2:
            raise ValueError("Forecast history must contain three observations")
        forecasts = (D(values[origin]), sum(map(D, values[origin-2:origin+1])) / 3,
                     D(values[target-12]))
        rows.append({
            "month": target + 1, "origin": origin + 1, "actual": values[target],
            "forecasts": [float(x) for x in forecasts],
            "errors": [float(x - values[target]) for x in forecasts],
        })
    return rows

"""Chronological baselines and driver scenarios for an original synthetic case."""
from decimal import Decimal as D


def evaluate_forecasts(values, season, start):
    if not 1 <= season <= start < len(values):
        raise ValueError("Require training history, a full season and a holdout")
    errors = []
    for i in range(start, len(values)):
        actual = values[i]
        rolling = sum(values[i - 3:i], D(0)) / 3 if i >= 3 else values[i - 1]
        errors.append((abs(actual - values[i - 1]), abs(actual - rolling),
                       abs(actual - values[i - season])))
    return [sum(col) / len(errors) for col in zip(*errors)]


def scenarios(volumes, price, unit_cost, fixed, investment, rate):
    """Annual contribution used as a cash proxy only in this synthetic case."""
    if rate <= -1:
        raise ValueError("Invalid discount rate")
    for q in volumes:
        annual = q * (price - unit_cost) - fixed
        yield annual, -investment + annual / (1 + rate) + annual / (1 + rate) ** 2


def switching_volume(price, unit_cost, fixed, investment, rate):
    """First whole-unit annual volume with non-negative two-year NPV."""
    from fractions import Fraction
    from math import ceil
    if price <= unit_cost or rate <= -1 or fixed < 0 or investment < 0:
        raise ValueError("Positive unit margin and admissible assumptions required")
    base = 1 + Fraction(rate)
    factor = 1 / base + 1 / base**2
    return ceil((Fraction(fixed) + Fraction(investment) / factor)
                / (Fraction(price) - Fraction(unit_cost)))

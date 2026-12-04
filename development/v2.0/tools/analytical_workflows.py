"""Validated local adapters for the bounded v2.0 analytical models."""
from decimal import Decimal, ROUND_HALF_UP
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re

CASES = Path(__file__).resolve().parents[1] / "cases"


def load_model(name, relative):
    spec = spec_from_file_location(name, CASES / relative)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require_fields(data, fields):
    if not isinstance(data, dict) or set(data) != set(fields):
        raise ValueError(f"Expected fields: {', '.join(fields)}")


def money(value):
    if not isinstance(value, str) or not re.fullmatch(r"-?[0-9]{1,12}(\.[0-9]{1,6})?", value):
        raise ValueError("Use a decimal string with at most twelve whole and six fractional digits")
    return Decimal(value)


def investment(data):
    fields = ("currency", "unit_price", "unit_cost", "annual_fixed",
              "upfront", "discount_rate", "volumes")
    require_fields(data, fields)
    currency = data["currency"]
    volumes = data["volumes"]
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise ValueError("Specify a three-letter currency")
    if not isinstance(volumes, list) or not 1 <= len(volumes) <= 100 or any(
        type(volume) is not int or not 0 <= volume <= 10**12 for volume in volumes
    ):
        raise ValueError("Specify 1–100 non-negative whole annual volumes")
    price, cost, fixed, upfront, rate = (money(data[k]) for k in fields[1:-1])
    if cost < 0 or rate < 0:
        raise ValueError("This model requires non-negative unit cost and discount rate")
    model = load_model("planning_workflow", "decision-controls/planning.py")
    boundary = model.switching_volume(price, cost, fixed, upfront, rate)
    requested = sorted(set(volumes))
    rows = []
    def displayed(value):
        return str(value.quantize(Decimal(".01"), rounding=ROUND_HALF_UP))

    for volume, (cash, npv) in zip(requested, model.scenarios(requested, price, cost, fixed, upfront, rate)):
        rows.append({"annual_units": volume, "annual_cash_proxy": displayed(cash),
                     "npv": displayed(npv), "meets_boundary": volume >= boundary,
                     "cumulative_npv": [displayed(x) for x in (-upfront, -upfront+cash/(1+rate), npv)]})
    return {"assumptions": data, "years": 2, "break_even_annual_units": boundary, "scenarios": rows}


def forecasting(data):
    require_fields(data, ("monthly_counts", "first_target", "horizons"))
    rows = data["monthly_counts"]
    horizons = data["horizons"]
    first = data["first_target"]
    if (not isinstance(rows, list) or not 13 <= len(rows) <= 240 or
        not isinstance(horizons, list) or not horizons or
        any(type(h) is not int or not 1 <= h <= 12 for h in horizons) or
        not isinstance(first, str)):
        raise ValueError("Provide contiguous monthly counts, an explicit first target, and horizons in 1–12")
    periods, counts = [], []
    previous = None
    for row in rows:
        require_fields(row, ("month", "count"))
        month, count = row["month"], row["count"]
        if not isinstance(month, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", month):
            raise ValueError("Months must use YYYY-MM")
        year, number = map(int, month.split("-"))
        if year < 1 or type(count) is not int or not 0 <= count <= 10**12:
            raise ValueError("Months need a positive year and a non-negative bounded integer count")
        index = year * 12 + number
        if previous is not None and index != previous + 1:
            raise ValueError("Months must be contiguous and strictly ordered")
        periods.append(month)
        counts.append(count)
        previous = index
    if first not in periods:
        raise ValueError("First target is outside the observed months")
    model = load_model("origin_workflow", "forecast-review/origin.py")
    slices = {}
    for horizon in sorted(set(horizons)):
        audited = model.evaluate(counts, horizon, periods.index(first), len(counts))
        scores = [sum(abs(row["errors"][i]) for row in audited) / len(audited)
                  for i in range(len(model.METHODS))]
        slices[horizon] = {
            "mae": dict(zip(model.METHODS, scores)),
            "audit": [{**row, "month": periods[row["month"]-1], "origin": periods[row["origin"]-1]}
                      for row in audited],
        }
    return {"first_target": first, "last_target": periods[-1], "horizons": slices}


def staffing(data):
    require_fields(data, ("vacancies", "eligible_assignments"))
    if not all(isinstance(data[k], list) for k in data) or not 1 <= len(data["vacancies"]) <= 120:
        raise ValueError("Provide a bounded nonempty vacancy list and eligible assignments")
    shifts, costs = [], {}
    for row in data["vacancies"]:
        require_fields(row, ("day", "shift"))
        shifts.append(validate_names(row["day"], row["shift"]))
    for row in data["eligible_assignments"]:
        require_fields(row, ("day", "shift", "worker", "cost_pence"))
        key = validate_names(row["day"], row["shift"], row["worker"])
        if key in costs:
            raise ValueError("Duplicate eligible assignment")
        costs[key] = row["cost_pence"]
    model = load_model("cover_workflow", "staffing-decision/model.py")
    return model.plan(shifts, costs)


def validate_names(*values):
    if any(not isinstance(v, str) or not v.strip() for v in values):
        raise ValueError("Day, shift and worker names must be nonempty strings")
    return tuple(v.strip() for v in values)


EXECUTORS = {"T-INVEST": investment, "T-ORIGIN": forecasting, "T-COVER": staffing}


def apply_analytical(route, path):
    def unique_fields(pairs):
        data = {}
        for key, value in pairs:
            if key in data:
                raise ValueError(f"Duplicate JSON field: {key}")
            data[key] = value
        return data

    with path.open(encoding="utf-8") as stream:
        data = json.load(stream, object_pairs_hook=unique_fields)
    return {"input_file": path.name, **EXECUTORS[route](data)}

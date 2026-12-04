"""Compare two arms at a common mix with conditional sampling intervals."""
from fractions import Fraction
from math import sqrt
from statistics import NormalDist


def check(data):
    if data.get("grain") != "group_arm_binary_count":
        raise ValueError("Requires mutually exclusive group-by-arm binary counts")
    if len(data["arms"]) != 2 or len(set(data["arms"])) != 2:
        raise ValueError("Two distinct arms required")
    groups = data["groups"]
    if len(groups) < 2 or len(set(groups)) != len(groups):
        raise ValueError("Two or more distinct groups required")
    pairs = []
    for group, row in zip(groups, data["counts"], strict=True):
        if len(row) != 2:
            raise ValueError("Both arms must be declared for each group")
        for arm, (hit, seen) in zip(data["arms"], row, strict=True):
            if (hit is None) != (seen is None):
                raise ValueError("Missing counts must be paired")
            if hit is not None and (type(hit) is not int or type(seen) is not int or not 0 <= hit <= seen):
                raise ValueError("Require 0 <= events <= sample")
            pairs.append((group, arm, hit, seen))
    return pairs


def interval(hit, seen):
    """95% Wilson interval. Undefined samples remain unavailable."""
    if not seen:
        return None
    z = NormalDist().inv_cdf(.975)
    p = hit / seen
    adjustment = z*z/seen
    centre = (p+adjustment/2)/(1+adjustment)
    margin = z*sqrt(p*(1-p)/seen+adjustment/(4*seen))/(1+adjustment)
    return max(0,centre-margin), min(1,centre+margin)


def analyse(data):
    pairs = check(data)
    raw, adjusted = [], []
    for arm in data["arms"]:
        rows = [(hit, seen) for _, role, hit, seen in pairs if role == arm]
        observed = [(hit, seen) for hit, seen in rows if seen]
        total = sum(seen for _, seen in observed)
        raw.append(Fraction(sum(hit for hit, _ in observed), total) if total else None)
        adjusted.append(sum(Fraction(hit, seen) for hit, seen in observed)/len(rows)
                        if len(observed) == len(rows) else None)
    result = {"raw": raw, "adjusted": adjusted, "pairs": pairs}
    if "margin_pence" in data:
        if any(type(data[key]) is not int or data[key] < 0 for key in ("margin_pence","increment_pence")):
            raise ValueError("Non-negative integer monetary assumptions required")
        result["commercial_pence"] = ((adjusted[0]-adjusted[1])*data["margin_pence"]-data["increment_pence"]
                                      if None not in adjusted else None)
    return result

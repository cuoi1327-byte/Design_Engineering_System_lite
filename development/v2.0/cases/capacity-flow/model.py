"""Minimum cost for two origins, one period, integer quantities and lane limits."""
import re


def assess(brief, data):
    words = " ".join(re.findall(r"[a-z0-9]+", brief.casefold()))
    cost = re.search(r"\b(least .*spend|lowest .*charge|minimum .*cost|cheapest)\b", words)
    service = re.search(r"\b(cover every|can every .* receive|meet all|deliver to every)\b", words)
    if re.search(r"\b(forecast|predict|do not|do not limit|split across days)\b", words):
        return "clarify"
    if not (cost and service):
        return "no_match"
    if data.get("grain") != "origin_destination_period":
        return "ineligible"
    return "allocation"


def integer(value):
    if type(value) is not int or value < 0:
        raise ValueError("Expected non-negative integer quantities and pence")
    return value


def allocate(data):
    sources, destinations = data["sources"], data["destinations"]
    if len(sources) != 2 or not destinations:
        raise ValueError("Requires two origins and at least one destination")
    for group in (sources, destinations):
        names = [name for name, _ in group]
        if len(names) != len(set(names)) or any(not name.strip() for name in names):
            raise ValueError("Distinct non-empty node names required")
    first, second = data["lanes"]
    limits = [integer(amount) for _, amount in sources]
    demand = [integer(amount) for _, amount in destinations]
    lower, upper, difference = [], [], []
    for required, a, b in zip(demand, first, second, strict=True):
        capacity_a, cost_a = map(integer, a)
        capacity_b, cost_b = map(integer, b)
        lower.append(max(0, required - capacity_b))
        upper.append(min(required, capacity_a))
        difference.append(cost_a - cost_b)
    min_use = max(sum(lower), sum(demand) - limits[1])
    max_use = min(sum(upper), limits[0])
    if any(lo > hi for lo, hi in zip(lower, upper, strict=True)) or min_use > max_use:
        raise ValueError("Infeasible demand, depot or lane constraints")
    # Start with mandatory first-origin quantities. Every remaining unit has
    # the same marginal price within a lane. Use the cheapest differences
    # first, including non-saving units only where origin two would overflow.
    quantities = lower.copy()
    used = sum(quantities)
    for i in sorted(range(len(demand)), key=lambda j: (difference[j], j)):
        bound = max_use if difference[i] < 0 else min_use
        extra = max(0, min(upper[i] - quantities[i], bound - used))
        quantities[i] += extra
        used += extra
    return [
        (origin, target, amount, limit, cost)
        for j, (target, need) in enumerate(destinations)
        for origin, amount, (limit, cost) in (
            (sources[0][0], quantities[j], first[j]),
            (sources[1][0], need - quantities[j], second[j]),
        )
    ]

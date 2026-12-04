"""Exact minimum-cost coverage for a small, independent daily staffing problem."""
from collections import defaultdict
from itertools import permutations


def plan(shifts, costs):
    """Map (day, shift) vacancies to workers, at most one assignment per day.

    Costs are whole non-negative pence indexed by (day, shift, worker).
    Omitted combinations are ineligible. The model has no cross-day constraints.
    """
    by_day = defaultdict(set)
    eligible = defaultdict(set)
    for day, shift in shifts:
        if shift in by_day[day]:
            raise ValueError("Duplicate vacancy")
        by_day[day].add(shift)
    for (day, shift, worker), cost in costs.items():
        if type(cost) is not int or cost < 0 or shift not in by_day.get(day, ()):
            raise ValueError("Invalid cost or vacancy")
        eligible[day].add(worker)
    assignments = []
    shortages = []
    for day, vacancies in sorted(by_day.items()):
        names = sorted(vacancies)
        workers = sorted(eligible[day])
        if len(workers) > 8:
            raise ValueError("At most eight eligible workers per day in this exact model")
        candidates = []
        for choice in permutations(workers, len(names)):
            keys = [(day, shift, worker) for shift, worker in zip(names, choice)]
            if all(key in costs for key in keys):
                candidates.append((sum(costs[key] for key in keys), choice, keys))
        if not candidates:
            shortages.append(day)
        else:
            _, _, keys = min(candidates)
            assignments.extend(keys)
    if shortages:
        return {"status": "infeasible", "blocked_days": shortages,
                "assignments": [], "cost_pence": None}
    return {"status": "optimal", "blocked_days": [],
            "assignments": assignments, "cost_pence": sum(costs[key] for key in assignments)}

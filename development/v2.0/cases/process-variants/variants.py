"""Ordered case variants with explicit denominators and display limits."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Event:
    case: str
    sequence: int
    at: datetime
    activity: str


def summarise(events, visible=5, admitted=None):
    if visible < 1:
        raise ValueError("Display limit must be positive")
    cases, keys = defaultdict(list), set()
    for event in events:
        key = (event.case, event.sequence)
        if key in keys or not event.case or not event.activity or event.sequence < 1 or event.at.utcoffset() is None:
            raise ValueError(f"Invalid event: {key}")
        keys.add(key)
        cases[event.case].append(event)
    counts = Counter()
    for case, stream in cases.items():
        ordered = sorted(stream, key=lambda event: event.sequence)
        if any(left.at > right.at for left, right in zip(ordered, ordered[1:])):
            raise ValueError(f"Non-monotone timestamps: {case}")
        route = tuple(event.activity for event in ordered)
        if admitted is None or route in admitted:
            counts[route] += 1
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return {
        "input_cases": len(cases),
        "filtered_cases": sum(counts.values()),
        "shown": ranked[:visible],
        "omitted_cases": sum(count for _, count in ranked[visible:]),
    }

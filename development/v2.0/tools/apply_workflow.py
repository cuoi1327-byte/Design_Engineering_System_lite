"""Execute an approved, deterministic specialist workflow inside v2.0."""
import argparse
import csv
from datetime import datetime
import json
from pathlib import Path
import sys

from select_resource import REGISTRY, select_techniques, terms

OVERLAY = REGISTRY.parent
sys.path.insert(0, str(OVERLAY / "cases" / "process-variants"))
from variants import Event, summarise


def read_events(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        fields = ("case", "sequence", "at", "activity")
        if tuple(reader.fieldnames or ()) != fields:
            raise ValueError("Expected CSV columns case,sequence,at,activity in that order")
        result = []
        for row in reader:
            try:
                if None in row:
                    raise ValueError("Unexpected extra column")
                result.append(Event(row["case"].strip(), int(row["sequence"]),
                                    datetime.fromisoformat(row["at"]), row["activity"].strip()))
            except (AttributeError, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid CSV input at line {reader.line_num}") from exc
    return result


def process_evidence(path, limit, closing_activity):
    events = read_events(path)
    all_routes = summarise(events, visible=max(1, len(events)))
    matching = {route for route, _ in all_routes["shown"] if route[-1] == closing_activity}
    scopes = {
        "All cases": {route for route, _ in all_routes["shown"]},
        "Closed cases": matching,
    }
    scopes["Open cases"] = scopes["All cases"] - matching
    views = {}
    for name, admitted in scopes.items():
        view = summarise(events, visible=limit, admitted=admitted)
        view["repeated_cases"] = sum(count for route, count in all_routes["shown"]
                                     if route in admitted and len(set(route)) != len(route))
        views[name] = view
    return {
        "input_file": path.name,
        "closing_activity": closing_activity,
        "visible_limit": limit,
        "views": views,
    }


def apply(task, path, limit=5, closing_activity=None):
    words = terms(task) - {"a", "an", "and", "as", "at", "by", "for", "in", "of", "on", "or", "the", "to", "with"}
    candidates = select_techniques(" ".join(sorted(words)), REGISTRY / "TECHNIQUES.tsv", 2)
    if not candidates:
        raise ValueError("No specialist workflow matches the task")
    top = candidates[0]
    if len(candidates) > 1 and len(top["matched_terms"]) == len(candidates[1]["matched_terms"]):
        raise ValueError("The task matches multiple workflows equally")
    route = top["id"]
    if route == "T-PATH":
        if not closing_activity or not closing_activity.strip():
            raise ValueError("Closing activity must be nonempty for an event-log task")
        evidence = process_evidence(path, limit, closing_activity.strip())
    else:
        from analytical_workflows import EXECUTORS, apply_analytical

        if route not in EXECUTORS:
            raise ValueError(f"{route} is available for reference only")
        if closing_activity is not None or path.suffix.casefold() != ".json":
            raise ValueError(f"{route} requires a local analytical JSON input without event-log options")
        evidence = apply_analytical(route, path)
    return {
        "route": route,
        "matched_terms": top["matched_terms"],
        **evidence,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task", help="A natural-language business question")
    cli.add_argument("events", type=Path, help="Local event CSV or analytical JSON input")
    cli.add_argument("--closes-at", help="Activity that closes an event-log case when it is the final event")
    cli.add_argument("--limit", type=int, default=5)
    args = cli.parse_args()
    try:
        result = apply(args.task, args.events, args.limit, args.closes_at)
    except (OSError, ValueError, csv.Error) as exc:
        cli.exit(2, f"{exc}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

"""Read-only selection from the v2.0 public-source catalogue."""
import argparse
import csv
import json
import re
from pathlib import Path

REGISTRY = Path(__file__).resolve().parents[1] / "registry"


def terms(value):
    return set(re.findall(r"[a-z0-9]+", value.casefold()))


def select(query, registry, limit):
    wanted = terms(query)
    with registry.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    ranked = []
    for row in rows:
        matched = wanted & terms(" ".join(row[k] for k in
                            ("repository", "capability", "next_source_target")))
        if matched:
            ranked.append({**row, "matched_terms": sorted(matched),
                           "reuse_status": "Review pin, file licence and compatibility before reuse"})
    ranked.sort(key=lambda row: (-len(row["matched_terms"]), row["repository"].casefold()))
    return ranked[:limit]


def select_techniques(query, registry, limit):
    wanted = terms(query)
    with registry.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    ranked = []
    for row in rows:
        matched = wanted & terms(f"{row['id']} {row['problem']} {row['mechanism']}")
        if matched:
            for key in ("evidence", "deliverable"):
                relative = Path(row[key])
                root = registry.parent.parent.resolve()
                resolved = (root / relative).resolve()
                if not resolved.is_relative_to(root) or not resolved.is_file():
                    raise ValueError(f"Invalid {key} for {row['id']}")
            ranked.append({**row, "matched_terms": sorted(matched)})
    return sorted(ranked, key=lambda row: (-len(row["matched_terms"]), row["id"]))[:limit]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("query")
    cli.add_argument("--limit", type=int, choices=range(1, 9), default=4)
    cli.add_argument("--registry", type=Path)
    cli.add_argument("--techniques", action="store_true", help="retrieve isolated v2.0 techniques")
    args = cli.parse_args()
    try:
        registry = args.registry or REGISTRY / ("TECHNIQUES.tsv" if args.techniques else "REPOSITORIES.tsv")
        selector = select_techniques if args.techniques else select
        results = selector(args.query, registry, args.limit)
    except (OSError, KeyError, ValueError) as exc:
        cli.exit(2, f"Registry unavailable or invalid: {exc}\n")
    print(json.dumps({"status": "candidates" if results else "no_match",
                      "results": results}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

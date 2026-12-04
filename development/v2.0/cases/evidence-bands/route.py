"""Bounded routing: infer candidate intent, then require a matching evidence grain."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PATTERNS = {
    "capital": r"\b(?:capital outlay|recover (?:its |the )?(?:upfront cost|capital|outlay)|pay back|break even|discounted|investment|cash at risk)\b",
    "delivery": r"\b(?:outside the (?:planned )?range|breach|ran ahead|missed (?:the )?plan|outside tolerance)\b",
}
REQUIRED = {
    "capital": ("annual_cashflow", "years", {"period", "low", "base", "high"}),
    "delivery": ("ordered_interval", "observations", {"period", "low", "actual", "high"}),
}


def select(brief, data):
    query = " ".join(re.findall(r"[a-z0-9]+", brief.casefold()))
    if re.search(r"\b(?:do not|don t|not asking|without analysing|ignore)\b", query):
        return "clarify", "Exclusion language requires an analyst to confirm scope"
    intents = [name for name, pattern in PATTERNS.items() if re.search(pattern, query)]
    if len(intents) != 1:
        return ("clarify", "Multiple analytical intents") if intents else ("no_match", "No supported analytical intent")
    intent = intents[0]
    grain, key, fields = REQUIRED[intent]
    rows = data.get(key)
    if data.get("grain") != grain or not isinstance(rows, list) or len(rows) < 2:
        return "ineligible", f"Requires {grain} with at least two ordered periods"
    if not all(isinstance(row, dict) and fields <= row.keys() for row in rows):
        return "ineligible", "Required evidence columns absent"
    if intent == "capital" and not {"upfront", "discount_bps"} <= data.keys():
        return "ineligible", "Missing upfront spend or discount assumption"
    return intent, f"Analytical intent and declared evidence grain agree ({grain})"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("archive", "irrigation"))
    args = parser.parse_args()
    spec = json.loads((ROOT / f"{args.case}.json").read_text())
    print(json.dumps(select(spec["brief"], spec)))

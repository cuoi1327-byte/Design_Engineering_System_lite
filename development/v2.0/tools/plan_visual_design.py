"""Contextual visual selection for the supplementary v2 CLI.

Keep the frozen comparison selector as a subordinate candidate source. Explicit
product facts override conservative format detection from a prose brief.
"""
import argparse
import json
import re
from pathlib import Path

from select_design import candidates

# References point into the existing practice library, preferences and evidence.
COMMON = {
    "identity": ("Contextual visual identity", "docs/VISUAL-MECHANISMS.md"),
    "type": ("Reading measure and type by role", "docs/VISUAL-MECHANISMS.md"),
    "finish": ("Task-based rendered critique", "docs/VISUAL-MECHANISMS.md"),
}
OPTIONS = {
    "workspace-grid": ("Allocate evidence and controls by task", "docs/VISUAL-MECHANISMS.md"),
    "editorial-grid": ("Lead evidence with an independent reading measure", "docs/VISUAL-MECHANISMS.md"),
    "print-grid": ("Keep figures and assumptions together on the page", "docs/VISUAL-MECHANISMS.md"),
    "tonal-surface": ("Bound identity colour to a graphical region", "docs/VISUAL-MECHANISMS.md"),
    "data-colour": ("Separate analytical encodings from identity", "docs/VISUAL-MECHANISMS.md"),
    "coordinated-figures": ("Compare on compatible scales; expose grain and uncertainty", "docs/VISUAL-MECHANISMS.md"),
    "disclosure": ("Keep exact details reachable after the primary evidence", "docs/VISUAL-MECHANISMS.md"),
    "native-controls": ("Use intrinsic control sizing, named actions and visible focus", "docs/VISUAL-MECHANISMS.md"),
    "functional-icons": ("Pair state symbols with text and preserve focus geometry", "docs/VISUAL-MECHANISMS.md"),
    "accessible-caption": ("Keep the evidence statement and exact values next to each figure", "docs/VISUAL-MECHANISMS.md"),
}
FORMATS = {
    "workspace": r"(?<![\w-])(?:dashboard|analytical application|workbench)\b",
    "editorial": r"(?<![\w-])(?:public-facing (?:analytical )?website|editorial|microsite|data story)\b",
    "report": r"(?<![\w-])(?:commercial analysis report|decision memo|print brief|board paper|research report)\b",
}


def plan(brief, context=None, applied=None):
    context = {} if context is None else context
    applied = {} if applied is None else applied
    if not isinstance(context, dict) or not isinstance(applied, dict):
        raise ValueError("Context and implementation evidence must be objects.")
    if set(context) - {"format", "interaction", "evidence", "detail"}:
        raise ValueError("Unknown product fact.")
    choices = {
        "format": tuple(FORMATS),
        "interaction": ("interactive", "static"),
        "evidence": ("quantitative", "qualitative"),
        "detail": ("layered", "single"),
    }
    for key, value in context.items():
        if value not in choices[key]:
            raise ValueError(f"Unsupported {key} value.")
    # A format name is only an inference about output. Conflicting format
    # mentions require explicit product facts.
    hits = {name for name, pattern in FORMATS.items()
            if re.search(pattern, brief, re.IGNORECASE)}
    form = context.get("format") or (next(iter(hits)) if len(hits) == 1 else None)
    if not form:
        return {"status": "clarify_format", "possible_formats": sorted(hits), "trace": []}
    static = re.search(r"\b(?:without interaction|no interaction|non-interactive)\b", brief, re.IGNORECASE)
    if static and context.get("interaction") == "interactive":
        raise ValueError("Interactive product fact contradicts the brief.")
    interaction = context.get("interaction", "static" if form == "report" or static else
                              "interactive" if form == "workspace" else "unknown")
    detail = context.get("detail", "layered" if form != "report" else "single")
    # Numeric evidence needs both an analysis request and an identified unit.
    # Sparse briefs retain unknown and do not unlock quantitative encoding.
    analysis = re.search(r"\b(?:assess|compare|calculate|investigate|measure|analyse|analyze)\b", brief, re.IGNORECASE)
    measure = re.search(r"\b(?:rates?|percentages?|counts?|costs?|volumes?|balances?|hours?|totals?)\b", brief, re.IGNORECASE)
    evidence = context.get("evidence", "quantitative" if analysis and measure else "unknown")
    trace = []

    def record(key, entry, selected, reason):
        label, source = entry
        row = {"id": key, "knowledge": label, "source": source,
               "status": "selected" if selected else "rejected", "reason": reason}
        if key in applied:
            if not selected or not isinstance(applied[key], str) or not applied[key].strip():
                raise ValueError(f"Invalid implementation evidence for {key}.")
            row["implementation"] = applied[key]
        trace.append(row)

    for key, entry in COMMON.items():
        record(key, entry, True, "Applicable to the declared professional deliverable.")
    preferred = {"workspace": "workspace-grid", "editorial": "editorial-grid", "report": "print-grid"}[form]
    for key in ("workspace-grid", "editorial-grid", "print-grid"):
        record(key, OPTIONS[key], key == preferred, f"Primary deliverable format is {form}.")
    conditions = {
        "tonal-surface": (form != "report", "Consider identity surfaces where screen rendering is primary."),
        "data-colour": (evidence == "quantitative", "Requires known quantitative evidence and distinct colour roles."),
        "coordinated-figures": (evidence == "quantitative", "Requires quantitative evidence and declared comparability before drawing."),
        "disclosure": (detail == "layered" and interaction == "interactive", "Requires layered detail and an interactive deliverable."),
        "native-controls": (interaction == "interactive", "Requires a user-controlled state or action."),
        "functional-icons": (interaction == "interactive", "Requires functional states or actions to distinguish."),
        "accessible-caption": (evidence != "qualitative", "Provide an explicit reading and exact quantities when figures carry evidence."),
    }
    for key, (selected, reason) in conditions.items():
        record(key, OPTIONS[key], selected, reason)
    if set(applied) - {row["id"] for row in trace}:
        raise ValueError("Implementation evidence names unrecognised knowledge.")
    return {"status": "planned", "handoff_gate": {"required": True, "protocol": "docs/VISUAL-QUALITY-GATE.md", "browser_expression": "tools/quality_gate.js", "review": ["macro", "meso", "micro", "analytical neutrality"]}, "facts": {"format": form, "interaction": interaction,
            "evidence": evidence, "detail": detail}, "provided_facts": sorted(context),
            "trace": trace, "historical_comparison_candidates": candidates(brief)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", help="Business requirements as text")
    parser.add_argument("--context", type=Path, help="JSON file with format, interaction, evidence and detail")
    parser.add_argument("--applied", type=Path, help="JSON file of author-attested implementation references")
    args = parser.parse_args()
    try:
        result = plan(args.brief, json.loads(args.context.read_text()) if args.context else None,
                      json.loads(args.applied.read_text()) if args.applied else None)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

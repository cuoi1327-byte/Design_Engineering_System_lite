"""Retrieve verified comparison mechanisms without changing historical routing."""
import argparse
import json

from select_resource import REGISTRY, select_techniques, terms

FUNCTION_WORDS = {
    "a", "against", "an", "and", "are", "as", "at", "be", "by", "can",
    "do", "for", "from", "how", "in", "is", "its", "of", "on", "or",
    "should", "that", "the", "their", "these", "to", "what", "when",
    "where", "which", "with",
}


def candidates(brief):
    query = " ".join(sorted(terms(brief) - FUNCTION_WORDS))
    rows = select_techniques(query, REGISTRY / "CONTEXTUAL_COMPARISON.tsv", 8)
    return [row for row in rows if len(row["matched_terms"]) >= 2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief")
    args = parser.parse_args()
    rows = candidates(args.brief)
    print(json.dumps({"status": "candidates" if rows else "no_match", "results": rows},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

"""Read-only application of the four verified supplementary evidence families."""
import argparse
import csv
from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "cases"
REGISTRY = ROOT / "registry" / "INTEGRATED_CAPABILITIES.tsv"
MAX_INPUT_BYTES = 262_144

INTENTS = {
    "gap": r"\b(?:which (?:branches|teams|groups|sites)|below (?:the )?target|against (?:the )?target)\b",
    "trace": r"\b(?:daily changes|when did|when .* change|over time|trend)\b",
    "capital": r"\b(?:capital outlay|recover (?:the |its )?(?:upfront cost|capital|outlay)|pay back|break even|discounted (?:cost|value)|investment)\b",
    "delivery": r"\b(?:outside the (?:planned )?range|breach|missed (?:the )?plan|outside tolerance)\b",
    "allocation": r"\b(?:least .*spend|lowest .*charge|minimum .*cost|cheapest)\b",
    "mix": r"\b(?:fair comparison|production mixes differ|mix differs|same (?:group |visitor )?mix|different visitor types|composition differs)\b",
}

COMPATIBLE = {
    "group_counts": {"gap","trace"}, "annual_cashflow": {"capital"},
    "ordered_interval": {"delivery"}, "origin_destination_period": {"allocation"},
    "group_arm_binary_count": {"mix"},
}

TECHNIQUE = {"gap":"T-COMPARE","trace":"T-COMPARE","capital":"T-BANDS",
             "delivery":"T-BANDS","allocation":"T-ALLOCATE-2","mix":"T-MIX"}


def identify(brief, data):
    words = " ".join(re.findall(r"[a-z0-9]+", brief.casefold()))
    if re.search(r"\b(?:do not|don t|not asking|ignore|forecast|predict)\b", words):
        return "clarify", None, "Confirm exclusions or predictive scope before applying descriptive evidence."
    interpretations = {intent for intent, pattern in INTENTS.items() if re.search(pattern,words)}
    if "delivery" in interpretations:
        interpretations.discard("trace")  # explicit planned-range context resolves a generic timing phrase
    if "allocation" in interpretations and not re.search(r"\b(?:cover every|can every .* receive|every .* must receive|meet all|deliver to every)\b",words):
        interpretations.remove("allocation")
    grain = data.get("grain")
    if grain is None and "groups" in data and "target" in data and "counts" not in data:
        grain = "group_counts"
    if not interpretations:
        return "no_match", None, "No bounded candidate intent."
    if len(interpretations) > 1:
        return "clarify", None, "More than one actionable intent."
    intent, = interpretations
    if intent not in COMPATIBLE.get(grain, set()):
        return "ineligible", None, "The supplied grain does not support the requested analysis."
    if intent in {"gap","trace"}:
        has_periods = bool(data.get("periods"))
        declared = "trace" if intent == "trace" else "diagnose"
        if (intent == "trace") != has_periods or data.get("task",declared) != declared:
            return "ineligible", None, "Brief and reporting-period contract disagree."
    return "candidate", intent, "Intent and declared evidence grain agree; apply the model's input checks."


def record(intent):
    with REGISTRY.open(encoding="utf-8",newline="") as stream:
        rows = [row for row in csv.DictReader(stream,delimiter="\t") if row["id"]==TECHNIQUE[intent]]
    if len(rows) != 1:
        raise ValueError("One registered capability is required")
    item, = rows
    return item


def mechanism(item, filename):
    path = CASES / item["path"] / filename
    sys.path.insert(0, str(path.parent))
    spec = importlib.util.spec_from_file_location("supplementary_case", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def apply(data, intent, output):
    item = record(intent)
    module = mechanism(item, "build.py")
    if intent in {"gap","trace"}:
        data = {**data, "task": "trace" if intent=="trace" else "diagnose"}
        _, groups = module.resolve(data)
        rows = list(module.records(data,intent,groups))
        return module.render(data)[1] if output=="html" else {"records":rows}
    if intent in {"capital","delivery"}:
        rows = module.values(data,intent)
        return module.render(data,intent,rows) if output=="html" else {"records":rows}
    if intent == "allocation":
        rows = module.allocate(data)
        if output=="html":
            return module.render(data,rows,"museum" if data.get("presentation")=="museum" else "winter")
        return {"lanes":rows, "total_pence":sum(q*cost for _,_,q,_,cost in rows)}
    result = module.analyse(data)
    return module.render(data,result,"campaign" if "margin_pence" in data else "ceramics") if output=="html" else result


def load_input(path):
    resolved = path.resolve(strict=True)
    if not resolved.is_relative_to(ROOT) or not resolved.is_file() or resolved.suffix != ".json":
        raise ValueError("Specify a local JSON input inside the development overlay")
    with resolved.open("rb") as stream:
        payload=stream.read(MAX_INPUT_BYTES+1)
    if len(payload)>MAX_INPUT_BYTES:
        raise ValueError("Input exceeds the bounded analysis limit")
    data=json.loads(payload)
    if not isinstance(data,dict):
        raise ValueError("Expected a JSON object")
    return data


def encode(value):
    if isinstance(value,Fraction):
        return {"exact": str(value), "decimal": float(value)}
    raise TypeError(f"Unsupported value {type(value).__name__}")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief")
    parser.add_argument("input",type=Path)
    parser.add_argument("--format",choices=("plan","json","html"),default="plan")
    args=parser.parse_args()
    try:
        data=load_input(args.input)
        status,intent,reason=identify(args.brief,data)
        if intent is None:
            print(json.dumps({"status":status,"reason":reason},ensure_ascii=False))
            return 1
        item=record(intent)
        meta={"status":status,"intent":intent,"reason":reason,"technique":item}
        if args.format=="plan":
            print(json.dumps(meta,ensure_ascii=False,indent=2))
            return 0
        result=apply({**data,"brief":args.brief},intent,args.format)
        if args.format=="html":
            print(result,end="")
        else:
            print(json.dumps({**meta,"status":"executed","result":result},default=encode,ensure_ascii=False,indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"status":"rejected","reason":str(error)},ensure_ascii=False))
        return 2


if __name__=="__main__":
    raise SystemExit(main())

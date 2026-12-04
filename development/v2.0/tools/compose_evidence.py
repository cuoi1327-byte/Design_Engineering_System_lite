"""Compose separately routed evidence without implicit joins or aggregate mixing."""
import argparse
import csv
from io import BytesIO
from fractions import Fraction
from html import escape
import json
from pathlib import Path
import re
import subprocess
import sys

from apply_evidence import ROOT, load_input

CSS = """
*{box-sizing:border-box}body{margin:0;color:var(--ink);background:var(--base);font:1rem/1.45 system-ui,sans-serif}
main{max-width:84rem;margin:auto;padding:clamp(.8rem,3vw,2.25rem);container-type:inline-size}
header{border-bottom:1px solid var(--rule);padding:.1rem 0 .7rem}h1,h2,h3,p,figure{margin:0}
h1{font:clamp(1.85rem,4vw,3.1rem)/1.05 var(--heading);margin:.35rem 0}h2{font-size:1.12rem;margin:.2rem 0 .55rem}
h3{font-size:.93rem}.fine{font-size:.84rem;color:var(--quiet)}
.grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:.9rem;margin:.7rem 0}
.grid>section{grid-column:1/-1;min-width:0}.summary{display:flex;flex-wrap:wrap;gap:.38rem 1rem}
.summary strong,.num{font-variant-numeric:tabular-nums}.summary strong{font-size:1.2rem}
.sheet{background:var(--paper);padding:.68rem}.conditions{border-block:1px solid var(--rule);padding:.58rem 0}
.conditions ul{padding-inline-start:1.1rem;margin:.15rem 0}.bad{color:var(--bad)}
.plot{display:grid;gap:.4rem;margin:.7rem 0}.plot-row{display:grid;grid-template-columns:minmax(6rem,1fr) minmax(4rem,1.55fr) minmax(4rem,auto);align-items:center;gap:.4rem}
.bar{height:.9rem;width:100%;display:block;overflow:visible}.track{fill:var(--track)}.mark{fill:var(--accent)}.band{fill:var(--reference);opacity:.38}.ref{stroke:var(--ink);stroke-width:1;vector-effect:non-scaling-stroke}.point{fill:var(--accent);stroke:var(--paper);stroke-width:1;vector-effect:non-scaling-stroke}
.num{text-align:right}table{width:100%;border-collapse:collapse}th,td{padding:.4rem .23rem;border-bottom:1px solid var(--rule);text-align:left;overflow-wrap:anywhere}td.num,th.num{text-align:right}
a{color:var(--accent);text-underline-offset:.19em}a:focus-visible{outline:2px solid currentColor;outline-offset:3px}
footer{font-size:.84rem;color:var(--quiet);border-top:1px solid var(--rule);padding-top:.65rem}
@container(min-width:52rem){
.monitor .panel-1{grid-column:1/8}.monitor .panel-2{grid-column:8/-1}
.decision .conditions{grid-column:9/-1;grid-row:span 2;align-self:start}.decision .panel-1,.decision .panel-2{grid-column:1/9}
.decision .panel-1 .detail,.decision .panel-2 .detail{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:1rem}
}
@media print{.grid{display:block}table,figure{break-inside:avoid}}
"""
THEMES = {
    "monitor": "--ink:#192b32;--quiet:#425763;--base:#eef3f6;--paper:#fbfdff;--rule:#adbfca;--accent:#1a586f;--track:#dce9ef;--reference:#4d899d;--bad:#8c3428;--heading:system-ui,sans-serif",
    "decision": "--ink:#222a25;--quiet:#49544c;--base:#f6f1e5;--paper:#fffaf0;--rule:#b4b7a7;--accent:#265b47;--track:#dce5d4;--reference:#8c6938;--bad:#8b3828;--heading:Georgia,serif",
}


def quantity(value):
    return Fraction(value["exact"]) if isinstance(value,dict) else value


def collect(question):
    source = ROOT / question["input"]
    result = subprocess.run(
        [sys.executable,"-B",ROOT/"tools"/"apply_evidence.py",question["question"],source,"--format","json"],
        capture_output=True,text=True,timeout=15,check=False)
    value=json.loads(result.stdout)
    if result.returncode:
        raise ValueError(f'{question["id"]}: {value["status"]}: {value["reason"]}')
    if value["status"]!="executed":
        raise ValueError(f'{question["id"]}: no executed evidence')
    return value


def panel(source, evidence):
    result, intent = evidence["result"], evidence["intent"]
    if intent == "gap":
        rows = [(group,quantity(rate),f"{met} / {total}" if total is not None else "Unavailable",(Fraction(str(source["target"])),))
                for group,_,met,total,rate in result["records"]]
        metrics = {"coverage_count":sum(value is not None for _,value,_,_ in rows)}
        return rows, metrics, 1, "ratio", "Marker: site service target"
    if intent == "delivery":
        rows = [(period,actual,f"{low}–{high}" if low is not None else "Plan unavailable",
                 (low,high) if low is not None else ())
                for period,low,actual,high in result["records"]]
        metrics = {"exceptions":sum(low is not None and actual is not None and not low<=actual<=high
                                    for _,low,actual,high in result["records"])}
        upper=max((v for row in result["records"] for v in row[1:] if v is not None),default=1)
        return rows, metrics, max(upper,1), source["unit"], "Band: plan; mark: actual"
    if intent == "mix":
        rows=[(arm,quantity(adjusted),f"Observed {display(quantity(raw),'ratio')}",
               (quantity(raw),) if raw is not None else ())
              for arm,adjusted,raw in zip(source["arms"],result["adjusted"],result["raw"],strict=True)]
        return rows, {"coverage_count":sum(v is not None for _,v,_,_ in rows)}, 1,"ratio", "Marker: observed; bar: same-mix rate"
    if intent == "allocation":
        rows=[(f"{a} → {b}",q,f"Lane limit {limit}",(limit,))
              for a,b,q,limit,_ in result["lanes"]]
        metrics={"quantity":sum(v for _,v,_,_ in rows),"cost_pence":result["total_pence"]}
        return rows, metrics, max(1,*(row[3] for row in result["lanes"])), source["unit"], "Marker: lane limit"
    raise ValueError(f"Compound presentation does not yet support {intent}")


def conditions(spec, panels):
    measures={(p["id"],k):v for p in panels for k,v in p["metrics"].items()}
    bounds={}
    for rule in spec.get("conditions", []):
        key=(rule["panel"],rule["metric"])
        if key not in measures:
            raise ValueError("Unknown panel metric; cross-grain combination is not supported")
        low,high=rule.get("min"),rule.get("max")
        if low is None and high is None:
            raise ValueError("A condition needs a minimum or maximum")
        if any(v is not None and type(v) is not int for v in (low,high)):
            raise ValueError("Condition bounds must be integers")
        previous=bounds.get(key, (None,None))
        lowers=[v for v in (previous[0],low) if v is not None]
        uppers=[v for v in (previous[1],high) if v is not None]
        merged=(max(lowers,default=None),min(uppers,default=None))
        if None not in merged and merged[0]>merged[1]:
            raise ValueError("Contradictory bounds on the same metric")
        bounds[key]=merged
    return [{"id":key[0],"metric":key[1],"actual":measures[key],"min":lo,"max":hi,
             "met":(lo is None or lo<=measures[key]) and (hi is None or measures[key]<=hi)}
            for key,(lo,hi) in bounds.items()]


def compose(spec):
    if spec["edition"] not in THEMES or not 2<=len(spec["questions"])<=6:
        raise ValueError("Choose an existing edition and two to six scoped questions")
    ids=[row["id"] for row in spec["questions"]]
    if len(set(ids))!=len(ids) or any(not re.fullmatch(r"[a-z][a-z0-9-]{0,30}",name) for name in ids):
        raise ValueError("Unique safe panel IDs required")
    panels=[]
    for question in spec["questions"]:
        source=load_input(ROOT/question["input"])
        evidence=collect(question)
        rows,metrics,maximum,unit,legend=panel(source,evidence)
        panels.append({"id":question["id"],"title":source["title"],"brief":question["question"],
                       "technique":evidence["technique"]["id"],"grain":source["grain"],
                       "rows":rows,"metrics":metrics,"maximum":maximum,"unit":unit,"legend":legend})
    return {"title":spec["title"],"period":spec["period"],"edition":spec["edition"],
            "panels":panels,"conditions":conditions(spec,panels)}


def display(value,unit):
    if value is None:
        return "Unavailable"
    if unit=="ratio":
        return f"{float(value):.1%}"
    return f"{value:,}"


def metric_display(key,value):
    if key=="cost_pence":
        return "Dispatch cost",f"£{value/100:,.2f}"
    captions={"coverage_count":"Comparable groups","quantity":"Quantity delivered","exceptions":"Out-of-plan intervals"}
    return captions[key],str(value)


def csv_text(value):
    return "'" + value if value.lstrip().startswith(("=", "+", "-", "@")) else value


def report(bundle):
    title=escape(bundle["title"])
    items=[]
    for index,p in enumerate(bundle["panels"],1):
        values,lines=[],[]
        for label,value,note,refs in p["rows"]:
            spelling=display(value,p["unit"])
            positions=[float(ref/p["maximum"])*100 for ref in refs]
            width=0 if value is None else float(value/p["maximum"])*100
            if p["technique"]=="T-BANDS":
                band=(f'<rect class="band" x="{positions[0]:.3f}" width="{positions[1]-positions[0]:.3f}" height="10"/>' if refs else "")
                shape=band+(f'<circle class="point" cx="{width:.3f}" cy="5" r="2.5"/>' if value is not None else "")
            else:
                shape=f'<rect class="mark" width="{width:.3f}" height="10"/>' if value is not None else ""
                if refs:
                    shape+=f'<path class="ref" d="M{positions[0]:.3f} 0V10"/>'
            values.append(f'<div class="plot-row"><span>{escape(label)}</span>'
                          f'<svg class="bar" aria-hidden="true" viewBox="0 0 100 10" preserveAspectRatio="none">'
                          f'<rect class="track" width="100" height="10"/>{shape}</svg><span class="num">{spelling}</span></div>')
            lines.append(f'<tr><th scope="row">{escape(label)}</th><td class="num">{spelling}</td><td>{escape(note)}</td></tr>')
        metrics="".join(f'<span>{caption} <strong>{shown}</strong></span>'
                        for caption,shown in (metric_display(key,value) for key,value in p["metrics"].items()))
        items.append(f'''<section class="sheet panel-{index}" id="{p["id"]}" tabindex="-1" aria-labelledby="heading-{index}">
<h2 id="heading-{index}">{escape(p["title"])}</h2><p>{escape(p["brief"])}</p><p class="fine">{escape(p["grain"])} · {escape(p["technique"])}</p>
<div class="summary">{metrics}</div><div class="detail"><figure class="plot" aria-label="Scale from zero to {display(p["maximum"],p["unit"])}">{''.join(values)}<figcaption class="fine">{escape(p["legend"])} · 0 to {display(p["maximum"],p["unit"])}</figcaption></figure>
<table><thead><tr><th scope="col">Group</th><th scope="col" class="num">{escape(p["unit"])}</th><th scope="col">Basis</th></tr></thead>
<tbody>{''.join(lines)}</tbody></table></div></section>''')
    checks=[]
    for c in bundle["conditions"]:
        bounds="; ".join(f"{k} {metric_display(c['metric'],c[k])[1]}" for k in ("min","max") if c[k] is not None)
        caption,shown=metric_display(c["metric"],c["actual"])
        state="Met" if c["met"] else "Not met"
        checks.append(f'<li><strong class="{"" if c["met"] else "bad"}">{state}</strong> · {caption}: {shown} ({bounds})</li>')
    if checks:
        items.insert(0,f'<section class="conditions"><h2>Acceptance checks</h2><ul>{"".join(checks)}</ul></section>')
    links=" · ".join(f'<a href="#{p["id"]}">{escape(p["title"])}</a>' for p in bundle["panels"])
    return f'''<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
<title>{title}</title><style>:root{{{THEMES[bundle["edition"]]}}}{CSS}</style><body class="{bundle["edition"]}">
<main><header><p class="fine">{escape(bundle["period"])}</p><h1>{title}</h1><nav aria-label="Evidence sections">{links}</nav></header><div class="grid">{"".join(items)}</div>
<footer>Source bases are shown per panel. No implicit join or cross-grain total.</footer></main></body></html>'''


def write_csv(bundle):
    writer=csv.writer(sys.stdout,lineterminator="\n")
    writer.writerow(("kind","panel","grain","series","unit","value","basis","min","max","outcome"))
    for p in bundle["panels"]:
        writer.writerows(("observation",p["id"],p["grain"],csv_text(name),csv_text(p["unit"]),
                          str(value) if value is not None else "",csv_text(note),"","","")
                         for name,value,note,_ in p["rows"])
    for item in bundle["conditions"]:
        writer.writerow(("condition",item["id"],"",item["metric"],"pence" if item["metric"]=="cost_pence" else "count",item["actual"],"",
                         item["min"],item["max"],"Met" if item["met"] else "Not met"))


def presentation(bundle):
    sys.path.insert(0, str(ROOT/"cases"/"workflow-assurance"))
    from office import write_slides
    checks=[]
    for item in bundle["conditions"]:
        caption,actual=metric_display(item["metric"],item["actual"])
        marks=", ".join(f"{key} {metric_display(item['metric'],item[key])[1]}"
                        for key in ("min","max") if item[key] is not None)
        checks.append(f'{caption}: {actual} ({marks}) · {"Met" if item["met"] else "Not met"}')
    slides=[(bundle["title"],[bundle["period"],"Separate grains; no cross-grain totals."])]
    slides.extend(("Acceptance checks",checks[i:i+4]) for i in range(0,len(checks),4))
    for p in bundle["panels"]:
        rows=[f'{name}: {display(value,p["unit"])} · {note}'
              for name,value,note,_ in p["rows"]]
        slides.extend((p["title"],rows[i:i+4]) for i in range(0,len(rows),4))
    buffer=BytesIO()
    write_slides(slides,buffer)
    return buffer.getvalue()


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("brief",type=Path)
    cli.add_argument("--format",choices=("json","html","csv","pptx"),default="json")
    args=cli.parse_args()
    try:
        bundle=compose(load_input(args.brief))
        if args.format=="html":
            print(report(bundle),end="")
        elif args.format=="csv":
            write_csv(bundle)
        elif args.format=="pptx":
            sys.stdout.buffer.write(presentation(bundle))
        else:
            print(json.dumps(bundle,default=str,ensure_ascii=False,indent=2))
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as error:
        print(json.dumps({"status":"rejected","reason":str(error)},ensure_ascii=False),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())

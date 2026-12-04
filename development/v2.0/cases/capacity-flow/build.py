"""Original layered SVG and reconciled route ledger for two dispatch briefs."""
import csv
from html import escape
import json
from pathlib import Path
import sys

from model import allocate, assess

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "workflow-assurance"))
from office import write_slides

sys.path.insert(0, str(HERE.parents[3]))
from tools.colour_intelligence.science import map_oklch

STYLE = """
*{box-sizing:border-box} body{margin:0;color:var(--ink);background:var(--ground);font:1rem/1.44 system-ui,sans-serif}
main{max-width:82rem;padding:clamp(.85rem,3vw,2.4rem);margin:auto;container-type:inline-size}
header{padding:.45rem 0 .85rem;border-bottom:1px solid var(--edge)}
h1,h2,p,ul{margin:0}h1{font:clamp(2rem,4vw,3.15rem)/1.04 Georgia,serif;margin:.24rem 0}
.museum h1{font:680 clamp(1.9rem,3.7vw,2.9rem)/1.08 system-ui,sans-serif}
h2{font-size:1.08rem;margin-bottom:.38rem}.eyebrow,.fine,figcaption{color:var(--quiet);font-size:.86rem}
.eyebrow{text-transform:uppercase;letter-spacing:.08em}
.grid{display:grid;gap:.9rem;grid-template-columns:repeat(12,minmax(0,1fr));margin:.85rem 0}
.grid>*{grid-column:1/-1;min-width:0}
.summary{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.5rem 1rem}
.summary strong{display:block;font-size:1.45rem;font-variant-numeric:tabular-nums}
.flow{background:var(--paper);padding:.7rem}.flow svg{width:100%;display:block;height:auto}
.audit{border-top:1px solid var(--edge);padding-top:.6rem}
figure{margin:0}svg text{font:12px system-ui,sans-serif;fill:var(--ink)}
svg .source-a{fill:var(--a);stroke:var(--a)}svg .source-b{fill:var(--b);stroke:var(--b)}
svg .link{fill:none;stroke-opacity:.55}svg .node{stroke:none}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{text-align:left;border-bottom:1px solid var(--edge);padding:.38rem .24rem;overflow-wrap:anywhere}
.num{text-align:right;white-space:nowrap}
a{color:var(--a);text-underline-offset:.18em}a:focus-visible{outline:2px solid currentColor;outline-offset:3px}
footer{padding-top:.7rem;border-top:1px solid var(--edge)}
@container(min-width:52rem){
.summary{grid-column:1/4;align-content:start;grid-template-columns:1fr;grid-row:span 2}
.flow{grid-column:4/-1}.audit{grid-column:4/10}.constraints{grid-column:10/-1}
.museum .summary{grid-column:1/-1;grid-row:auto;grid-template-columns:repeat(4,minmax(0,1fr))}
.museum .flow{grid-column:1/9}.museum .audit{grid-column:9/-1}.museum .constraints{grid-column:1/-1}
}
@media(max-width:42rem){.flow{display:none}}
@media print{.grid{display:block}.flow{display:block}table,figure{break-inside:avoid}}
"""


def roles(case):
    # Commission-specific hues, with neutral grounds and two route identities.
    ground, origin_a, origin_b = (90, 245, 51) if case == "winter" else (130, 165, 320)
    specs = {"ground": (.96, .014, ground), "paper": (.989, .009, ground),
             "ink": (.28, .024, origin_a), "quiet": (.43, .024, origin_a),
             "edge": (.73, .015, ground), "a": (.46, .09, origin_a),
             "b": (.49, .11, origin_b)}
    return {key: map_oklch(*args)["hex"] for key, args in specs.items()}


def geometry(data, rows):
    total = sum(n for _, n in data["destinations"])
    scale = 115 / max(1, total)
    positive = [row for row in rows if row[2]]
    origins = [name for name, _ in data["sources"]]
    targets = [name for name, _ in data["destinations"]]
    out = [sum(q for a, _, q, _, _ in positive if a == name) for name in origins]
    incoming = [sum(q for _, b, q, _, _ in positive if b == name) for name in targets]
    def offsets(keys, counts):
        return {name: 22 + i * 37 + scale * sum(counts[:i]) for i, name in enumerate(keys)}
    left, right = offsets(origins, out), offsets(targets, incoming)
    cursor_left, cursor_right = left.copy(), right.copy()
    links, nodes = [], []
    for origin, target, amount, _, _ in positive:
        width = amount * scale
        y0, y1 = cursor_left[origin] + width/2, cursor_right[target] + width/2
        cursor_left[origin] += width
        cursor_right[target] += width
        css = "source-a" if origin == origins[0] else "source-b"
        links.append(f'<path class="link {css}" data-qty="{amount}" stroke-width="{width:.5f}" d="M145 {y0:.4f} C220 {y0:.4f} 250 {y1:.4f} 325 {y1:.4f}"/>')
    for i, (name, qty) in enumerate(zip(origins, out, strict=True)):
        y = left[name]
        css = "source-a" if i == 0 else "source-b"
        nodes.append(f'<rect class="node {css}" x="138" y="{y:.4f}" width="7" height="{qty*scale:.5f}"/>')
        nodes.append(f'<text x="130" y="{y+qty*scale/2+5:.3f}" text-anchor="end">{escape(name)} · {qty}</text>')
    for name, qty in zip(targets, incoming, strict=True):
        y = right[name]
        nodes.append(f'<rect class="node" x="325" y="{y:.4f}" width="7" height="{qty*scale:.5f}" fill="currentColor"/>')
        nodes.append(f'<text x="342" y="{y+qty*scale/2+5:.3f}">{escape(name)} · {qty}</text>')
    return "".join(links + nodes)


def render(data, rows, case):
    cost = sum(q*c for _, _, q, _, c in rows)
    used = sum(q for _, _, q, _, _ in rows)
    capacity = sum(n for _, n in data["sources"])
    items = (("Demand met", f'{used} {escape(data["unit"])}'), ("Variable cost", f"£{cost/100:.2f}"),
             ("Unused origin capacity", str(capacity-used)), ("Scope", escape(data["period"])))
    summary = "".join(f'<div><span class="fine">{label}</span><strong>{value}</strong></div>' for label, value in items)
    table = "".join(f'<tr><th scope="row">{escape(a)} → {escape(b)}</th><td class="num">{q}</td>'
                    f'<td class="num">{cap}</td><td class="num">{q*c/100:.2f}</td></tr>' for a,b,q,cap,c in rows)
    title = escape(data["title"])
    palette = ";".join(f"--{name}:{value}" for name,value in roles(case).items())
    return f"""<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
<title>{title}</title><style>:root{{{palette}}}{STYLE}</style><body class="{case}"><main>
<header><p class="eyebrow">Allocation evidence · Synthetic</p><h1>{title}</h1><p>{escape(data['brief'])}</p></header>
<div class="grid"><section class="summary" aria-label="Decision metrics">{summary}</section>
<section class="flow"><h2>Dispatch relationships</h2><figure><svg viewBox="0 0 490 {42+37*(len(data['destinations'])-1)+115}" role="img" aria-label="Dispatch ribbons proportional to quantities; exact values in the lane ledger">{geometry(data,rows)}</svg>
<figcaption>Width represents dispatched quantity. Ribbons show relationships, not geography. <a href="#audit">Lane ledger</a></figcaption></figure></section>
<section class="audit" id="audit" tabindex="-1"><h2>Lane ledger</h2><table><thead><tr><th scope="col">Lane</th><th scope="col">Sent</th><th scope="col">Limit</th><th scope="col">GBP</th></tr></thead><tbody>{table}</tbody></table></section>
<section class="constraints"><h2>Acceptance conditions</h2><p>Every destination's required quantity is met. Source and lane limits are respected. Charges are linear per unit for one period.</p></section></div>
<footer class="fine">Illustrative dispatch plan · Excludes fixed charges, sequencing and service windows.</footer>
</main></body></html>
"""


def build(name):
    data = json.loads((HERE/f"{name}.json").read_text())
    if assess(data["brief"], data) != "allocation":
        raise ValueError("Request does not support this dispatch model")
    rows = allocate(data)
    (HERE/f"{name}.html").write_text(render(data, rows, name))
    with (HERE/f"{name}.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("Origin","Destination","Quantity","Lane capacity","Unit pence","Cost pence"))
        writer.writerows((*row, row[2]*row[4]) for row in rows)
    cost = sum(q*c for _,_,q,_,c in rows)
    load = sum(q for _,_,q,_,_ in rows)
    write_slides([
        (data["title"], [f"Dispatch {load} {data['unit']} at GBP {cost/100:.2f} variable cost.",
                        "All destination requirements and lane limits met. Synthetic planning data."]),
        ("Operating constraints", ["Single period, two origins, integer dispatch quantities.",
                                   "No fixed transport charges, routing sequence or time windows.",
                                   "Lane-level reconciliation is available in the accompanying ledger."]),
    ], HERE/f"{name}.pptx")


if __name__ == "__main__":
    for case in ("winter","museum"):
        build(case)

"""Static evidence layouts, robust colour roles and cross-format output."""
import csv
from fractions import Fraction
from html import escape
import json
from pathlib import Path
import sys

from analysis_model import analyse, interval

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
from tools.colour_intelligence.science import map_oklch
sys.path.insert(0, str(HERE.parent / "workflow-assurance"))
from office import write_slides

CSS = """
*{box-sizing:border-box}body{margin:0;background:var(--ground);color:var(--ink);font:1rem/1.44 system-ui,sans-serif}
main{max-width:82rem;margin:auto;padding:clamp(.85rem,3vw,2.4rem);container-type:inline-size}
header{border-bottom:1px solid var(--edge);padding:.25rem 0 .9rem}
h1,h2,p,figure{margin:0}h1{font:clamp(1.9rem,4vw,3.25rem)/1.06 Georgia,serif;margin:.2rem 0}
.ceramics h1{font:700 clamp(1.8rem,3.7vw,2.9rem)/1.08 system-ui,sans-serif}
h2{font-size:1.1rem;margin-bottom:.48rem}
.kicker,.foot,.fine{color:var(--quiet);font-size:.86rem}.kicker{text-transform:uppercase;letter-spacing:.075em}
.deck{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:.9rem;margin:.9rem 0}
.deck>*{grid-column:1/-1;min-width:0}.decision{background:var(--paper);padding:.7rem}
.names,.context{display:flex;flex-wrap:wrap;gap:.4rem .8rem;margin:.28rem 0}
.names span{display:inline-flex;align-items:center;gap:.3rem}.names i{width:.65rem;height:.65rem;background:var(--a);border-radius:50%}.names span+span i{background:var(--b);border-radius:0}
svg{width:100%;height:auto;display:block;background:var(--paper)}svg text{font:13px system-ui,sans-serif;fill:var(--ink)}
svg .axis{stroke:var(--edge);fill:none}svg .range{stroke-width:2.3}svg .a{stroke:var(--a);fill:var(--a)}svg .b{stroke:var(--b);fill:var(--b)}
.figure-grid{display:grid;gap:.55rem}.figure-grid>figure{min-width:0}.ledger{border-top:1px solid var(--edge);padding-top:.6rem}
table{width:100%;border-collapse:collapse;table-layout:fixed}
td,th{text-align:left;border-bottom:1px solid var(--edge);padding:.38rem .24rem;overflow-wrap:anywhere}
.num{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.summary dd{margin:0;font-weight:690;font-variant-numeric:tabular-nums}.summary dt{font-size:.84rem;color:var(--quiet)}
.summary{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.42rem;margin:.5rem 0}
.decision h2{margin-bottom:.3rem}.decision p{margin-top:.4rem}
a{color:var(--a);text-underline-offset:.18em}a:focus-visible{outline:2px solid currentColor;outline-offset:2px}
footer{border-top:1px solid var(--edge);padding-top:.6rem}
@container (min-width:53rem){
.campaign .figure{grid-column:1/9;grid-row:1}.campaign .decision{grid-column:9/-1;grid-row:1/span 2}
.campaign .ledger{grid-column:1/9}
.ceramics .decision{grid-column:1/-1}.ceramics .summary{grid-template-columns:repeat(4,minmax(0,1fr))}
.ceramics .figure{grid-column:1/7}.ceramics .ledger{grid-column:7/-1}
}
@container(min-width:41rem){.figure-grid{grid-template-columns:minmax(0,1.45fr) minmax(0,1fr)}}
@media(max-width:36rem){.num{white-space:normal}table{font-size:.89rem}th,td{padding-inline:.15rem}}
@media print{.deck{display:block}figure,table{break-inside:avoid}}
"""


def palette(case):
    paper, first, second, below, above = (92, 250, 55, 25, 165) if case == "campaign" else (165, 174, 318, 37, 235)
    role = {"ground":(.962,.016,paper),"paper":(.989,.006,paper),"ink":(.265,.026,first),
            "quiet":(.43,.025,first),"edge":(.72,.025,paper),"a":(.45,.105,first),"b":(.47,.115,second)}
    out = {key: map_oklch(*coords)["hex"] for key,coords in role.items()}
    return out, below, above


def tint(delta, below, above):
    strength = min(abs(float(delta))/.05, 1)
    if strength == 0:
        return map_oklch(.97,0,below)["hex"]
    return map_oklch(.97-.12*strength,.09*strength,below if delta < 0 else above)["hex"]


def label(value):
    return f"{float(value):.2%}" if value is not None else "—"


def geometry(data, pairs):
    estimates = [interval(k,n) for _,_,k,n in pairs if n]
    top = max((high for _,high in estimates),default=1)
    # Use a disclosed common scale rounded outwards to 10 percentage points.
    from math import ceil
    maximum = max(.1,ceil(top*10)/10)
    def px(value):
        return 123 + 245*value/maximum
    height = 47 + 54*len(data["groups"])
    svg = [f'<path class="axis" d="M123 15V{height-28}H368"/>']
    for tick in (0, maximum/2, maximum):
        svg.append(f'<text x="{px(tick):.2f}" y="{height-8}" text-anchor="middle">{tick:.0%}</text>')
    for index, (group,arm,hit,seen) in enumerate(pairs):
        group_i, arm_i = divmod(index,2)
        y = 28 + group_i*54 + arm_i*19
        cls = "a" if arm_i == 0 else "b"
        if arm_i == 0:
            svg.append(f'<text x="5" y="{y+5}">{escape(group)}</text>')
        if not seen:
            svg.append(f'<text x="127" y="{y+5}">Unavailable</text>')
            continue
        lo,hi = interval(hit,seen)
        p = px(hit/seen)
        svg.append(f'<path class="range {cls}" d="M{px(lo):.2f} {y}H{px(hi):.2f}"/>')
        svg.append(f'<circle class="a" cx="{p:.2f}" cy="{y}" r="4"/>' if arm_i == 0
                   else f'<rect class="b" x="{p-4:.2f}" y="{y-4}" width="8" height="8"/>')
    return (f'<svg role="img" aria-label="Observed rates and individual 95% Wilson intervals, '
            f'common scale from 0 to {maximum:.0%}; exact counts in the table." viewBox="0 0 389 {height}">'
            + "".join(svg) + '</svg>')


def mix_geometry(result):
    observed, adjusted = result["raw"], result["adjusted"]
    if None in [*observed, *adjusted]:
        return '<p class="fine">A complete comparison mix is unavailable.</p>'
    from math import ceil
    maximum = max(.05,ceil(float(max([*observed,*adjusted]))*20)/20)
    marks = [f'<text x="75" y="139" text-anchor="middle">Observed</text>',
             f'<text x="195" y="139" text-anchor="middle">Same mix</text>']
    def yy(v):
        return 112 - 92*float(v)/maximum
    for tick in (0,maximum):
        marks.append(f'<path class="axis" d="M50 {yy(tick):.2f}H217"/>')
        marks.append(f'<text x="4" y="{yy(tick)+4:.2f}">{tick:.0%}</text>')
    for i, (raw, standard) in enumerate(zip(observed,adjusted,strict=True)):
        cls = "a" if i == 0 else "b"
        marks.append(f'<path class="range {cls}" d="M75 {yy(raw):.2f}L195 {yy(standard):.2f}"/>')
        for x,v in ((75,raw),(195,standard)):
            y=yy(v)
            marks.append(f'<circle class="a" cx="{x}" cy="{y:.2f}" r="4"/>' if i == 0
                         else f'<rect class="b" x="{x-4}" y="{y-4:.2f}" width="8" height="8"/>')
    return '<svg role="img" aria-label="Observed and equal-weight rates for both arms; exact values in summary" viewBox="0 0 225 148">'+''.join(marks)+'</svg>'


def render(data, result, case):
    colours, below, above = palette(case)
    tokens = ";".join(f"--{key}:{value}" for key,value in colours.items())
    sums = [(f"{arm} · observed", label(value)) for arm,value in zip(data["arms"],result["raw"],strict=True)]
    sums += [(f"{arm} · same mix", label(value)) for arm,value in zip(data["arms"],result["adjusted"],strict=True)]
    summary = "".join(f'<div><dt>{escape(key)}</dt><dd>{value}</dd></div>' for key,value in sums)
    names = "".join(f'<span><i aria-hidden="true"></i>{escape(arm)}</span>' for arm in data["arms"])
    rows = []
    for group, (_,_,a,na), (_,_,b,nb) in zip(data["groups"],result["pairs"][::2],result["pairs"][1::2],strict=True):
        delta = Fraction(a,na)-Fraction(b,nb) if na and nb else None
        bg = tint(delta,below,above) if delta is not None else colours["paper"]
        change = f"{float(delta)*100:+.1f}" if delta is not None else "—"
        counts = [f"{hit}/{seen}" if seen else "—" for hit,seen in ((a,na),(b,nb))]
        rows.append(f'<tr><th scope="row">{escape(group)}</th><td class="num">{counts[0]}</td>'
                    f'<td class="num">{counts[1]}</td><td class="num" style="background:{bg}">{change}</td></tr>')
    consequence = ""
    if "commercial_pence" in result and result["commercial_pence"] is not None:
        consequence = f"<p>Under the supplied contribution and cost assumptions, switching from B to A changes contribution by {float(result['commercial_pence']):+.0f}p per visitor at the common mix. A causal uplift has not been established.</p>"
    figure = f"""<section class="figure"><h2>{escape(data['metric'])} by group</h2><div class="names">{names}</div><div class="figure-grid">
<figure>{geometry(data,result['pairs'])}<figcaption class="fine">Each interval describes one sample rate.
These are not intervals for the difference between arms. <a href="#ledger">Compare counts and rates</a></figcaption></figure><figure>{mix_geometry(result)}<figcaption class="fine">How common weighting changes the ordering. Separate percentage scale.</figcaption></figure></div></section>"""
    decision = f'<aside class="decision"><h2>Observed and equal-weight mix</h2><dl class="summary">{summary}</dl><p class="fine">Same-mix rates give each group equal weight. Partial coverage withholds the adjusted value.</p>{consequence}</aside>'
    ledger = f"""<section class="ledger" id="ledger" tabindex="-1"><h2>Count reconciliation</h2>
<table><thead><tr><th scope="col">Group</th><th scope="col" class="num">{escape(data['arms'][0])}</th>
<th scope="col" class="num">{escape(data['arms'][1])}</th><th scope="col" class="num">Gap (pp)</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<p class="fine">Cells show events/sample. Gap is first arm minus second arm. Colour uses a centred scale saturated at ±5 percentage points.</p></section>"""
    body = decision+figure+ledger
    title = escape(data["title"])
    return f"""<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
<title>{title}</title><style>:root{{{tokens}}}{CSS}</style><body class="{case}"><main>
<header><p class="kicker">{escape(data['decision'])} · Synthetic stratified sample</p>
<h1>{title}</h1><p>{escape(data['brief'])}</p></header><div class="deck">{body}</div>
<footer class="foot">Illustrative data; no random allocation, repeated-unit or clustering information supplied.</footer></main></body></html>
"""


def build(case):
    data = json.loads((HERE/f"{case}.json").read_text())
    result = analyse(data)
    (HERE/f"{case}.html").write_text(render(data,result,case))
    with (HERE/f"{case}.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["Group","Arm","Events","Sample","Observed","Lower 95%","Upper 95%"])
        for group,arm,k,n in result["pairs"]:
            bounds = interval(k,n)
            writer.writerow([group,arm,k,n,k/n if n else None,*(bounds or (None,None))])
    write_slides([
        (data["title"], [f"Observed: {' / '.join(map(label,result['raw']))}",
                        f"Equal group weights: {' / '.join(map(label,result['adjusted']))}",
                        f"Arms: {' / '.join(data['arms'])}. Synthetic sample."]),
        ("Evidence limits", ["Equal group weights are an illustrative comparison basis.",
                             "Individual Wilson intervals are not tests of arm differences.",
                             "Historical composition does not establish a causal treatment effect."]),
        *((("Commercial hurdle", [f"Estimated change: {float(result['commercial_pence']):+.0f}p per visitor.", "Supplied contribution and incremental cost assumptions.", "Validate price, cohort mix and incremental effect before rollout."]),) if result.get("commercial_pence") is not None else ()),
    ], HERE/f"{case}.pptx")


if __name__ == "__main__":
    for name in ("campaign","ceramics"):
        build(name)

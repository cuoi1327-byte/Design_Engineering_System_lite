"""Build original static analytical artefacts with identical source and audit rows."""
import csv
from fractions import Fraction
from html import escape
import json

from route import ROOT, select
from palette import surface_roles

CSS = """
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:var(--bg);font:1rem/1.48 system-ui,sans-serif}
main{max-width:78rem;padding:clamp(.9rem,3vw,2.4rem);margin:auto;container-type:inline-size}
header,.deck,footer{border-bottom:1px solid var(--rule);padding-block:.4rem .8rem}
header{display:grid;gap:.2rem}h1,h2,p{margin:0}h1{font:clamp(1.8rem,4vw,3.1rem)/1.03 Georgia,serif}
.monitor h1{font:700 clamp(1.7rem,3vw,2.6rem)/1.1 system-ui,sans-serif}
h2{font-size:1.14rem;margin-bottom:.36rem}.overline,.fine{font-size:.86rem;color:var(--muted)}
.overline{letter-spacing:.07em;text-transform:uppercase}
.deck{display:grid;gap:1rem;grid-template-columns:repeat(12,minmax(0,1fr));margin:.8rem 0}
.trend,.facts,.audit{grid-column:1/-1;min-width:0}
.facts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.48rem}
.summary{font-size:1.15rem}.capital .facts .summary{text-align:left}.number{text-align:right;font-variant-numeric:tabular-nums}
figure{margin:0}svg{display:block;width:100%;height:auto;background:#fff}
svg text{font:12px system-ui,sans-serif;fill:var(--ink)}
.axis{stroke:var(--rule)}.envelope{fill:var(--wash)}.series{fill:none;stroke:var(--line);stroke-width:2.3}
.mark{fill:var(--line)}.event{fill:var(--exception)}.unknown{fill:white;stroke:var(--line);stroke-width:2}.range{stroke:var(--wash);stroke-width:5}.context{fill:var(--muted)}
td.number{white-space:nowrap}table{width:100%;border-collapse:collapse;table-layout:fixed}td,th{padding:.4rem .26rem;text-align:left;border-bottom:1px solid var(--rule);overflow-wrap:anywhere}
a{color:var(--line);text-underline-offset:.18em}a:focus-visible{outline:2px solid currentColor;outline-offset:3px}
footer{padding-top:.65rem}
@container (min-width: 52rem){
.capital .trend{grid-column:1/9}.capital .facts{grid-column:9/-1;grid-template-columns:1fr;grid-row:span 2;align-content:start}
.capital .audit{grid-column:1/9}.monitor .facts{grid-template-columns:repeat(3,minmax(0,1fr));grid-row:1}
.monitor .trend{grid-column:1/8}.monitor .audit{grid-column:8/-1;align-self:start}
}
@media(max-width:32rem){.capital .facts{grid-template-columns:1fr 1.6fr}.capital .facts div:last-child{grid-column:1/-1}.capital th:first-child{width:16%}}
@media print{.deck{display:block}figure,table,section{break-inside:avoid}}
"""


def values(data, route):
    source = data["years"] if route == "capital" else data["observations"]
    periods = [row["period"] for row in source]
    if len(set(periods)) != len(periods):
        raise ValueError("Duplicate reporting period")
    keys = ("low", "base" if route == "capital" else "actual", "high")
    rows = [(row["period"], *(row[key] for key in keys)) for row in source]
    for _, low, mid, high in rows:
        if any(item is not None and type(item) is not int for item in (low, mid, high)):
            raise ValueError("Integer observations required")
        if (low is None) != (high is None) or (low is not None and low > high):
            raise ValueError("Inconsistent range endpoints")
        if route == "capital" and (low is None or mid is None or not low <= mid <= high):
            raise ValueError("Complete ordered annual scenarios required")
        if route == "delivery" and any(item is not None and item < 0 for item in (low, mid, high)):
            raise ValueError("Page output cannot be negative")
    if route == "delivery":
        return rows
    if type(data["upfront"]) is not int or data["upfront"] <= 0:
        raise ValueError("Positive integer upfront cost required")
    if type(data["discount_bps"]) is not int or data["discount_bps"] < 0:
        raise ValueError("Non-negative integer discount rate required")
    factor = 1 + Fraction(data["discount_bps"], 10000)
    cumulative = [-Fraction(data["upfront"])] * 3
    out = [("Start", *cumulative)]
    for t, (label, *flows) in enumerate(rows, 1):
        cumulative = [value + flow / factor**t for value, flow in zip(cumulative, flows, strict=True)]
        out.append((label, *cumulative))
    return out


def runs(flags):
    start = None
    for i, eligible in enumerate([*flags, False]):
        if eligible and start is None:
            start = i
        if not eligible and start is not None:
            yield range(start, i)
            start = None


def geometry(rows, capital):
    observations = [item for row in rows for item in row[1:] if item is not None]
    low, high = min([0, *observations]), max([1, *observations])
    span = high - low
    xx = [44 + 290 * i / (len(rows)-1) for i in range(len(rows))]
    def yy(value):
        return 142 - float((value-low)/span) * 122

    def points(indices, col):
        return " ".join(f"{xx[i]:.2f},{yy(rows[i][col]):.2f}" for i in indices)

    marks = [f'<path class="axis" d="M44 {yy(0):.2f}H334"/>',
             f'<text x="6" y="{yy(0)+4:.2f}">0</text>']
    for value in (low, high):
        if value:
            label = f"{float(value)/1000:.0f}k" if capital else str(value)
            marks.append(f'<text x="6" y="{yy(value)+4:.2f}">{label}</text>')
    for segment in runs([row[1] is not None for row in rows]):
        if len(segment) > 1:
            marks.append(f'<polygon class="envelope" points="{points(segment,3)} {points(reversed(segment),1)}"/>')
        else:
            i = segment.start
            marks.append(f'<path class="range" d="M{xx[i]:.2f} {yy(rows[i][1]):.2f}V{yy(rows[i][3]):.2f}"/>')
    for segment in runs([row[2] is not None for row in rows]):
        if len(segment) > 1:
            marks.append(f'<polyline class="series" points="{points(segment,2)}"/>')
    for i, (label, lo, mid, hi) in enumerate(rows):
        if mid is not None:
            role = "unknown" if lo is None else ("event" if not lo <= mid <= hi else "mark")
            px, py = xx[i], yy(mid)
            if role == "event":
                marks.append(f'<path class="event" d="M{px:.2f} {py-5:.2f}l-5 9h10Z"/>')
            else:
                marks.append(f'<circle class="{role}" cx="{px:.2f}" cy="{py:.2f}" r="4"/>')
        anchor = "start" if i == 0 else "end" if i == len(rows)-1 else "middle"
        marks.append(f'<text x="{xx[i]:.2f}" y="164" text-anchor="{anchor}">{escape(label)}</text>')
    return "".join(marks)


def show(value, capital):
    if value is None:
        return "Unavailable"
    return f"£{float(value):,.2f}" if capital else f"{value:,}"


def table_value(value, capital):
    if value is None:
        return '<abbr title="Unavailable">—</abbr>'
    return f"{float(value):,.2f}" if capital else str(value)


def render(data, route, rows):
    capital = route == "capital"
    if capital:
        heading = "Cumulative discounted net value"
        a, b, c = (show(value, True) for value in rows[-1][1:])
        details = [("End-year base", b), ("Downside / upside", f"{a} / {c}"),
                   ("Ledger basis", f"£{data['upfront']:,} upfront · {data['discount_bps']/100:.1f}% annual discount")]
        note = "Band: supplied downside and upside cash scenarios. Values use year-end flows, GBP."
        columns = ("Period", "Low", "Base", "High")
    else:
        heading = "Daily output against plan"
        known = [row for row in rows if None not in row[1:]]
        late = sum(row[2] < row[1] for row in known)
        early = sum(row[2] > row[3] for row in known)
        details = [("Below plan", str(late)), ("Above plan", str(early)),
                   ("Comparable days", f"{len(known)} / {len(rows)}")]
        note = f"Band: planned range, in {escape(data['unit'])}. Open marker: plan unavailable. Triangle: outside plan."
        columns = ("Period", "Plan low", "Actual", "Plan high")
    side = "".join(f'<div><p class="fine">{k}</p><p class="summary number">{v}</p></div>' for k,v in details)
    table = "".join(
        f'<tr><th scope="row">{escape(row[0])}</th>' +
        "".join(f'<td class="number">{table_value(value,capital)}</td>' for value in row[1:]) + '</tr>' for row in rows)
    title = escape(data["title"])
    headers = "".join(f'<th scope="col">{name}</th>' for name in columns)
    composition = "capital" if capital else "monitor"
    facts = f'<aside class="facts" aria-label="Key measures">{side}</aside>'
    plot = f"""<section class="trend"><h2>{heading}</h2><figure>
<svg role="img" aria-label="{heading}. Exact figures in the comparison table." viewBox="0 0 350 178">{geometry(rows, capital)}</svg>
<figcaption class="fine">{note} <a href="#audit">Comparison table</a></figcaption></figure></section>"""
    audit = f'<section class="audit" id="audit" tabindex="-1"><h2>Comparison table{" · GBP" if capital else ""}</h2><table><thead><tr>{headers}</tr></thead><tbody>{table}</tbody></table></section>'
    content = plot + facts + audit if capital else facts + plot + audit
    tokens = ";".join(f"--{key}:{value}" for key, value in surface_roles(route).items())
    return f"""<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
<title>{title}</title><style>:root{{{tokens}}}{CSS}</style><main class="{composition}"><header><p class="overline">Synthetic {'investment appraisal' if capital else 'production monitor'}</p>
<h1>{title}</h1><p>{escape(data['brief'])}</p></header><div class="deck">{content}</div>
<footer class="fine">Illustrative evidence · {'Excludes tax, residual value and working capital.' if capital else 'Missing planned bounds are excluded from breach counts.'}</footer></main></html>
"""


def build(case):
    data = json.loads((ROOT / f"{case}.json").read_text())
    route, reason = select(data["brief"], data)
    if route not in ("capital", "delivery"):
        raise ValueError(reason)
    rows = values(data, route)
    (ROOT / f"{case}.html").write_text(render(data, route, rows))
    with (ROOT / f"{case}.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("Period", "Downside GBP", "Base GBP", "Upside GBP") if route == "capital"
                        else ("Period", "Plan low", "Actual", "Plan high"))
        for label, *row in rows:
            writer.writerow([label, *(f"{float(v):.2f}" if isinstance(v, Fraction) else v for v in row)])
    return route, reason


if __name__ == "__main__":
    for name in ("irrigation", "archive"):
        print(name, *build(name))

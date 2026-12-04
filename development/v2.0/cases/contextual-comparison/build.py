"""Render two evidence-led compositions with one quantitative scale contract."""
import argparse
import csv
from fractions import Fraction
from html import escape
from io import StringIO
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSS = """
:root{color-scheme:light;--ink:#142c29;--quiet:#4c615d;--paper:#f5f6f1;
--edge:#b9c9c3;--mark:#1c6457;--warning:#923a2d}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:1rem/1.45 system-ui,sans-serif}
main{max-width:76rem;margin:auto;padding:clamp(.9rem,3vw,2.3rem)}
header{border-bottom:1px solid var(--edge);padding-bottom:.8rem;margin-bottom:1rem}
.kicker{font-size:.81rem;letter-spacing:.065em;text-transform:uppercase;color:var(--quiet)}
h1{font:clamp(1.8rem,4vw,2.7rem)/1.03 Georgia,serif;margin:.35rem 0}h2{font-size:1.05rem;margin:.1rem 0 .65rem}
p{margin:.25rem 0 .7rem}.layout{display:grid;grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:1.4rem}
.gap svg{max-width:33rem}.trace .layout{grid-template-columns:1fr}.plots{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.85rem}
figure{margin:0}svg{display:block;width:100%;height:auto;color:var(--ink);background:#fff}
table{width:100%;border-collapse:collapse;table-layout:fixed;font-variant-numeric:tabular-nums}
td,th{padding:.48rem .32rem;border-bottom:1px solid var(--edge);text-align:left;overflow-wrap:anywhere}
a{color:#1c6457;text-underline-offset:.19em}a:focus-visible{outline:2px solid currentColor;outline-offset:3px}.number{text-align:right}.note,figcaption{color:var(--quiet);font-size:.88rem}
.guide{stroke:#b9c9c3}.target{stroke:#923a2d;stroke-dasharray:5 4;stroke-width:1.5}
.mark{fill:#1c6457}.series{stroke:#1c6457;stroke-width:2;fill:none}.fine{fill:#4c615d}
svg text{font:12px system-ui,sans-serif;fill:currentColor}
@media(max-width:46rem){.layout,.plots{grid-template-columns:1fr}}
@media print{main{max-width:none;padding:0}figure,table{break-inside:avoid}}
"""

def rate(met, total):
    if met is None and total is None:
        return None
    if type(met) is not int or type(total) is not int or not 0 <= met <= total:
        raise ValueError("Counts must be paired non-negative integers")
    return Fraction(met, total) if total else None

def percentage(value):
    return "Unavailable" if value is None else f"{float(value):.1%}"

def x(value):
    if not 0 <= value <= 1:
        raise ValueError("Scale input outside percentage domain")
    return 48 + 252 * value

def resolve(data):
    groups = data["groups"]
    names = [group["name"] for group in groups]
    if not groups or len(set(names)) != len(names):
        raise ValueError("Distinct named groups required")
    periods = data.get("periods", [])
    if data["task"] == "diagnose" and not periods:
        return "gap", [(group["name"], [(group["met"], group["total"])]) for group in groups]
    if data["task"] == "trace" and len(periods) >= 3 and len(set(periods)) == len(periods):
        return "trace", [(group["name"], list(zip(group["met"], group["total"], strict=True)))
                         for group in groups]
    raise ValueError("Task and available periods do not support a comparable composition")

def svg(label, height, content):
    return f'<svg viewBox="0 0 326 {height}" role="img" aria-label="{escape(label, quote=True)}">{content}</svg>'

def gap_figure(rows, target):
    end = 47 + 46 * len(rows)
    tx = x(target)
    marks = [f'<path class="target" d="M{tx:.2f} 27V{end}"/>',
             f'<text x="{tx:.2f}" y="19" text-anchor="end">Target {float(target):.0%}</text>']
    for i, (name, counts) in enumerate(rows):
        value = rate(*counts[0])
        y = 58 + 46 * i
        marks.append(f'<text x="48" y="{y-13}">{escape(name)}</text>')
        marks.append(f'<path class="guide" d="M48 {y}H300"/>')
        if value is None:
            marks.append(f'<text class="fine" x="48" y="{y+16}">Unavailable</text>')
        else:
            pos = x(value)
            marks.append(f'<circle class="mark" cx="{pos:.2f}" cy="{y}" r="4.5"/>')
    for v in (0, 0.5, 1):
        marks.append(f'<text x="{x(v):.2f}" y="{end+21}" text-anchor="middle">{v:.0%}</text>')
    return svg("Branch comparison on a common 0 to 100 per cent scale. Exact values follow.",
               end + 32, "".join(marks))

def time_figure(name, counts, periods, target, low):
    if len(counts) != len(periods):
        raise ValueError("Count series and period labels differ in length")
    def ordinate(value):
        return 145 - 113 * (value - low) / (1 - low)

    target_y = ordinate(target)
    marks = [f'<path class="target" d="M48 {target_y:.2f}H300"/>',
             f'<text x="300" y="18" text-anchor="end">Target {target:.0%}</text>']
    last = None
    for i, ((met, total), period) in enumerate(zip(counts, periods, strict=True)):
        px = 48 + i * 252 / (len(periods) - 1)
        marks.append(f'<text x="{px:.2f}" y="169" text-anchor="middle">{escape(period)}</text>')
        value = rate(met, total)
        if value is None:
            marks.append(f'<text class="fine" x="{px:.2f}" y="135" text-anchor="middle">No data</text>')
            last = None
            continue
        py = ordinate(value)
        if last is not None:
            marks.append(f'<path class="series" d="M{last[0]:.2f} {last[1]:.2f}L{px:.2f} {py:.2f}"/>')
        marks.append(f'<circle class="mark" cx="{px:.2f}" cy="{py:.2f}" r="4"/>')
        last = px, py
    marks.extend(['<text x="7" y="36">100%</text>', f'<text x="13" y="149">{low:.0%}</text>'])
    return svg(f"{name}. Shared scale from {low:.0%} to 100 per cent. Missing values break the line.",
               183, "".join(marks))

def records(data, route, groups):
    for name, counts in groups:
        labels = data["periods"] if route == "trace" else [data["period"]]
        for period, (met, total) in zip(labels, counts, strict=True):
            yield name, period, met, total, rate(met, total)


def export_counts(data, route, groups):
    buffer = StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["Group", "Period", "Met", "Eligible", "Rate"])
    for name, period, met, total, value in records(data, route, groups):
        writer.writerow([name, period, met, total, percentage(value)])
    return buffer.getvalue()


def render(data):
    route, rows = resolve(data)
    if isinstance(data["target"], bool) or not isinstance(data["target"], (int, float)):
        raise ValueError("Numeric target required")
    target = Fraction(str(data["target"]))
    x(target)
    if route == "gap":
        figures = gap_figure(rows, target)
        label = "Same denominator definition across branches"
        title = "Compare branches against the target"
    else:
        observed = [rate(*pair) for _, pairs in rows for pair in pairs]
        observed = [value for value in observed if value is not None]
        low = 0.8 if observed and min([target, *observed]) >= Fraction(4, 5) else 0
        figures = '<div class="plots">' + "".join(
            f'<figure><h2>{escape(name)}</h2>{time_figure(name, counts, data["periods"], target, low)}</figure>'
            for name, counts in rows) + '</div>'
        label = f"Shared vertical scale {low:.0%} to 100%; gaps are not connected"
        title = "Compare daily trajectories"
    table = []
    for name, period, met, total, value in records(data, route, rows):
        table.append(f'<tr><th scope="row">{escape(name)}</th><td>{escape(period)}</td>'
                     f'<td class="number">{met if met is not None else "—"} / '
                     f'{total if total is not None else "—"}</td>'
                     f'<td class="number">{percentage(value)}</td></tr>')
    return route, f"""<!doctype html>
<html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{escape(data['title'])}</title><style>{CSS}</style>
<main class="{route}"><header><p class="kicker">Service performance · Synthetic data</p>
<h1>{escape(data['title'])}</h1><p>{escape(data['brief'])}</p></header>
<div class="layout"><section aria-label="{title}"><h2>{title}</h2>{figures}
<p class="note">{label}. <a href="#counts">Source counts</a></p></section>
<section id="counts" tabindex="-1" aria-label="Source counts"><h2>{escape(data['metric'])}</h2>
<table><thead><tr><th scope="col">Group</th><th scope="col">Period</th><th scope="col" class="number">Met / total</th>
<th scope="col" class="number">Rate</th></tr></thead><tbody>{''.join(table)}</tbody></table>
<p class="note">Denominator: eligible {escape(data['unit'])}. Unavailable is separate from zero.</p>
</section></div></main></html>
"""

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=("library", "heating"))
    case = parser.parse_args().case
    data = json.loads((HERE / f"{case}.json").read_text(encoding="utf-8"))
    route, html = render(data)
    (HERE / f"{case}.html").write_text(html, encoding="utf-8")
    _, groups = resolve(data)
    (HERE / f"{case}.csv").write_text(export_counts(data, route, groups), encoding="utf-8")
    print(f"{case}: {route}")

if __name__ == "__main__":
    main()

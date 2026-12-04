"""Bounded position and mark geometry for supplementary analytical SVG."""
from math import isfinite


def project(value, domain, extent):
    """Return a CSS/SVG coordinate. Missing is explicit; no silent clipping."""
    if value is None:
        return None
    low, high = domain
    if not all(isfinite(x) for x in (value, low, high, *extent)) or not low <= value <= high or low == high:
        raise ValueError("Value or scale outside the declared analytical domain")
    start, end = extent
    return float(start + (value-low)/(high-low)*(end-start))


def endpoint(x, y, kind):
    """Draw a constant geometry glyph. CSS assigns paint by analytical role."""
    if kind == "pin":
        return f'<path class="pin" d="M{x:.2f} {y:.2f}h.001" fill="none" stroke-linecap="round" vector-effect="non-scaling-stroke"/>'
    if kind == "circle":
        return f'<circle class="point circle" cx="{x:.2f}" cy="{y:.2f}" r="4.5"/>'
    if kind == "diamond":
        return f'<path class="point diamond" d="M{x:.2f} {y-5.2:.2f}l5.2 5.2-5.2 5.2-5.2-5.2z"/>'
    if kind == "square":
        return f'<rect class="point square" x="{x-4:.2f}" y="{y-4:.2f}" width="8" height="8" rx="1"/>'
    raise ValueError(f"Unrecognised mark kind: {kind}")

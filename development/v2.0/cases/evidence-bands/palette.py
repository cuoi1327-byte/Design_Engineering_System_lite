"""Construct contextual roles using the existing CI gamut mapper."""
import sys
from route import ROOT

sys.path.insert(0, str(ROOT.parents[3]))
from tools.colour_intelligence.science import map_oklch

# These hues describe the two commissioned examples, not industry defaults.
HUES = {"capital": (92, 165, 35), "delivery": (240, 252, 44)}


def surface_roles(context):
    paper, signal, exception = HUES[context]
    specs = {
        "bg": (.97, .014, paper),
        "ink": (.28, .025, signal),
        "muted": (.43, .025, signal),
        "rule": (.71, .024, signal),
        "line": (.44, .085, signal),
        "wash": (.91, .042, signal),
        "exception": (.43, .122, exception),
    }
    return {role: map_oklch(*coordinates)["hex"] for role, coordinates in specs.items()}

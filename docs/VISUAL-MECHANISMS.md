# Visual mechanism index

Use this index after deciding what the audience needs to understand or do.
Open the cited implementation and record where its mechanism fits. Contextual
frequency, data grain, contrast and user preferences take precedence.

| Question | Existing implementation to inspect | Rejection boundary |
| --- | --- | --- |
| How do comparable groups differ on a defined target or across ordered periods? | `development/v2.0/cases/contextual-comparison/build.py` separates eligibility, ordered trends, exact values and positional graphics. | No common denominator or comparable observation design. |
| Which counts can be compared before and after an explicit mix adjustment? | `development/v2.0/cases/mix-diagnostics/build.py` pairs signed magnitude, shape and individual sample intervals. | Missing groups, incompatible measurement or an implied causal estimate. |
| Which decisions change when bounds vary? | `development/v2.0/cases/evidence-bands/build.py` draws range, observed series, missing intervals and reference lines as distinct layers. | Unpaired bounds, inferred probability or interpolation without a basis. |
| Which bottlenecks matter on the actual canvas? | `development/v2.0/tools/inspect_viewport.js` and `inspect_visual_details.js` measure named regions, shared alignment and visible-area union. | Geometry does not measure attention or aesthetic quality. |
| What must remain legible across resizing? | `development/v2.0/tools/evidence_geometry.py` projects only a declared domain and can draw a non-scaling pin. Reuse the principle for marks that should stay optically equal. | No meaningful quantitative position channel; do not use a positional plot solely for variety. |

Keep a bounded warm/cool or high/low-chroma alternative in mind when a complete
product benefits from comparison. Verify colour proportions and semantics on
the actual surfaces. Typography choices must fit the reading and numeric
roles, both in local components and across regions. Illustrations, textures
and gradients may help explain relationships or establish identity. Explicitly
separate them from magnitude. If the deliverable only requires a simple bar
chart, consider the analytical necessity of a track, baseline and repeated unit.

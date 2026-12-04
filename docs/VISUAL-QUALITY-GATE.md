# Product acceptance gate

The normal skill path calls this gate after implementation and before
handoff. Record each artifact revision, data state, task, viewport and
expected behaviour. A missing browser is BLOCKED for render measurements.

1. Record the primary question, counterevidence, uncertainty and expected reading
   order. Choose the task's lead evidence and justify the relative emphasis.
   When materially different layouts fit the task, compare how their
   organisation changes the reading order and use of space. For a routine
   product select one appropriate composition without speculative mock-ups.
2. Run `tools/quality_gate.js` as a read-only function expression in a DevTools
   evaluation call in the approved browser. For example `(() => (FUNCTION)
   (SPEC))` wrapped as the evaluator's function. Replace FUNCTION with the
   file contents and SPEC with your scoped object. Required `primary` is a
   selector. Optional fields are `header`, `maxHeaderFraction`, `primaryByY`,
   `align` pairs `{a,b,edge,tolerance}`, `controls`, `minControlHeight`,
   `controlTolerance`, `numbers`, `surfaces`, `labelSelector` and `graphics`
   `[{selector,family}]`. Scope peers and limits to the intended task. Explicitly
   explain any checks omitted. A geometry measure is a pass or fail only for the
   stated product requirement. A candidate warning needs investigation.
3. Capture the rendered viewport and inspect at macro, meso and micro scales.
   Macro includes identity, visual centre, screen-space economy, complete
   questions and proportional emphasis. Meso includes shared alignment,
   depth and hue roles, chart suitability, evidence/claim links and typography.
   Micro includes numeral alignment, optical centring, mark/stroke weight,
   corner shape, control heights, focus, redundant units and borders. If colour
   already groups a surface, verify the purpose of each additional line.
   Preserve functional axes, thresholds, outlines and focus. Compare suitable
   tonal or graphical alternatives when the decision warrants it. No default
   palette, bar track, decoration rule or mandatory chart mix.
4. Reconcile exact values, scales, case boundaries, unknown and zero, uncertainty
   and interaction states. Check keyboard focus and accessible names on the
   normal route. Record evidence-linked dispositions and retest changes.
5. Keep numerical verification, browser findings, accessibility checks,
   self-critique and independent visual review separate. No score is produced
   by the gate. Neither the presence of a motif nor a low warning count
   establishes professional aesthetic quality.

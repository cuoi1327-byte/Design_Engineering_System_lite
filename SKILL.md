---
name: design-engineering-v2
description: Plan, verify and communicate business analysis and professional visual products with Codex.
---

# Design Engineering System v2.0.0-rc.1

Use this skill for business analysis, reports, decision-support tools, dashboards
and professional websites. Codex is the reasoning agent. Resolve the kit as the
directory holding this SKILL.md. Commands below are relative to that directory.
Use only authorised files, synthetic examples and approved browser contexts.

1. **Frame the task.** Write the decision, audience, questions, data grain,
   material gaps, risks and contrary evidence. Classify measured, derived and
   assumed values. Use `development/v2.0/tools/apply_workflow.py` or
   `apply_evidence.py` for an eligible analytical route. Reject incompatible data.
2. **Bind the selected visual mechanism.** For a designed product, call
   `python3 -B development/v2.0/tools/plan_visual_design.py "<brief>" --context <approved-context.json>`
   with the format, evidence and interactions that the task entitles.
   Read [the visual mechanism index](docs/VISUAL-MECHANISMS.md) and open the
   referenced release implementation for each material graphical decision. Record
   retrieved, considered, rejected and selected mechanisms with the relevant
   constraint and intended output region. A catalogue match alone is not an
   implementation. Record a simpler alternative when it fits the task.
3. **Implement and reconcile.** Produce from the approved data. Keep precise
   figures and definitions reachable. Do not manufacture data to fill space.
   Use the shared `evidence_geometry.py` when a bounded positional scale fits;
   omit it if the business task calls for a different encoding. Once built,
   record the actual implementation references in the planner's `--applied`
   input. Treat them as attestations awaiting review.
4. **Run the product acceptance gate before handing off.** Use
   [the gate protocol](docs/VISUAL-QUALITY-GATE.md) and evaluate
   `tools/quality_gate.js` in the authorised browser on the built product,
   using task-scoped selectors. Inspect the complete desktop and narrow
   compositions and relevant interaction states. For print/workbook/slides,
   use the applicable native or structural verification and label its scope.
   Disposition every material finding and correct demonstrated problems before
   acceptance. Re-run the affected checks. Record blocked checks if the
   authorised browser or native application is unavailable.
5. **Report.** Separate calculation, rendering, interaction and accessibility
   findings from aesthetic self-critique and independent reviewer judgement.
   List the actual outcomes, sources, assumptions and limitations. The kit
   does not authorise remote publication, access or peripheral execution.

For established v1.0 paths, do not install over a similarly named skill. Keep
sensitive input outside the kit, and obey default-deny project boundaries.

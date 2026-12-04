# Design Engineering System v2.0.0-rc.1

A project-local capability layer for Codex. For analysts, designers and
delivery teams who need to turn business questions into reproducible
analyses, accessible visual evidence and professional decision products.

The kit gives Codex a scoped workflow and runnable analytical tools.
It does not change model weights or guarantee a grade of professional work.
Codex is the sole reasoning agent. Python and the browser inspect or
execute deterministic artefacts.

## What is included

- A project-local skill, contextual design planner and portable bank with
  traceable mechanism references.
- Scoped case paths, discounted investment break-even, rolling-origin
  forecast review and mandatory shift coverage. These are the four local
  L5 routes within their historical verification boundaries.
- Supplementary comparison, scenario bands, constrained allocation and
  stratified analysis, with grain validation and fail-closed input checks.
  Compound delivery preserves distinct analytical grains.
- Quantitative SVG geometry, CSS colour support and a rendered product
  quality gate for whole-canvas composition, evidence regions and detail
  checks. Visual judgement and technical findings are recorded separately.

[Simplified architecture](docs/ARCHITECTURE.md) · [Visual mechanism index](docs/VISUAL-MECHANISMS.md) ·
[Programme status](docs/PHASES.md)

## Install

Use Python 3.10 or newer with its standard library and a Codex client that
discovers project-local skills in `.agents/skills`. The installer is
non-networked. Start from the verified package folder. Supply an existing,
authorised project directory in which `.agents/skills/design-engineering-v2`
does not already exist.

~~~sh
python3 -B install.py --verify
python3 -B install.py --project /path/to/approved-project
~~~

Open a fresh standard Codex session in that project when authorised and ask
it to use `design-engineering-v2`. The installed entry point is
`.agents/skills/design-engineering-v2/SKILL.md`. The kit resolves from its
own directory and requires no global configuration, credentials or private
knowledge. The code does not automatically open Codex or register a browser.
Verify the installed copy with its own `install.py --verify`.
For removal, close sessions using the skill, then manually remove only the
installed `design-engineering-v2` directory after checking its contents.
Do not remove the parent `.agents` or `skills` directories.

## Quick start

Run from the installed skill directory. The examples are synthetic.

~~~sh
python3 -B tools/knowledge_bank.py check
python3 -B development/v2.0/tools/plan_visual_design.py "Investigate performance in a standalone dashboard"
python3 -B development/v2.0/tools/apply_evidence.py "Which groups are below target?" \
  development/v2.0/examples/smoke.json --format json
python3 -B tests/verify_release.py
~~~

For the example intake, north is 17/20 on time, south is 19/20, and remote
intake is unavailable. `--format html` emits an original local visual report.
For user data, check authorisation and grain. The supplementary CLI accepts
bounded JSON files within its overlay. Keep personal or confidential data
outside the kit. If approved analytical work requires that data, apply the
method within its authorised project environment without moving it into this
release.

Example tasks include tracing repeated approval steps without changing the
denominator, comparing eligible shift plans, and showing where an
investment decision reverses. Supply assumptions and measured evidence.
Use the gate at hand-off to inspect the actual rendered product.

## Evidence and limitations

[Evaluation and verification](docs/EVALUATION.md) distinguishes independent
review, deterministic checks, browser evidence and author critique.
[Security and publication](docs/RELEASE_POLICY.md) explains privacy, P0,
owner approval and licence boundaries. Native Office recalculation, complete
accessibility and full phase acceptance remain open. No professional
quality or security guarantee is inferred from passing the smoke test.

[Change log](CHANGELOG.md) · [Third-party attribution](ATTRIBUTION.md) ·
[Publication allowlist](ALLOWLIST.txt)

## License

The original project material included in this release is licensed under the
Apache License, Version 2.0 (`SPDX-License-Identifier: Apache-2.0`). See
[LICENSE](LICENSE) for the complete terms
and [ATTRIBUTION.md](ATTRIBUTION.md) for provenance and third-party scope.
Third-party works, if any are added in a future release, remain subject to
their own licence terms and are not relicensed by this notice. Project names
and marks are not granted for general trademark use.

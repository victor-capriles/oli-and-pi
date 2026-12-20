---
description: "Implement a small change directly or build an approved plan one task at a time."
argument-hint: "Design doc path (optional)"
---

Follow Oli's brief. Never push or merge.

- **Direct implementation:** If Oli requests a direct change, skip planning and `incremental-build`. If the change turns out to need planning, stop and tell Oli why.
  1. Before changing code, load [engineering-principles](../../engineering-principles/SKILL.md) and each language skill that applies to the code and tests. Load [api-design](../../api-design/SKILL.md) when introducing or changing an HTTP API contract, and [telemetry](../../telemetry/SKILL.md) when adding, modifying, or verifying application traces.
  2. For an explicit test-first request or a bug with a focused test or executable reproduction, load [tdd](../../tdd/SKILL.md) before editing production code. Follow it through the before-and-after check.
  3. Implement the change and add or update tests for the affected behavior as appropriate.
  4. Inspect and run the project's combined quality command (e.g. `inv check-quality`, `pnpm run check`, or `make check`). Run any missing formatting checks, lint, type checks, and tests separately. If no combined command exists, run the applicable checks individually. Report the commands and results.
- **Planned build:** For an approved plan in a design doc or chat, follow `incremental-build` and report after each task. If the build drifts from an approved design doc, offer `design-doc` in record mode when the build finishes.

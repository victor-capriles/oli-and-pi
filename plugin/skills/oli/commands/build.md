---
description: "Implement a small change directly or build an approved plan one task at a time."
argument-hint: "Design doc path (optional)"
---

Follow Oli's brief. Never push or merge.

- **Direct implementation:** If Oli requests a direct change, skip planning and `incremental-build`. Apply `engineering-principles`, the relevant language skills, and `tdd` when applicable. If the change turns out to need planning, stop and tell Oli why. Otherwise, implement and verify the change.
  Inspect and run the project's combined quality command (e.g. `inv check-quality`, `pnpm run check`, or `make check`). Run any missing formatting checks, lint, type checks, and tests separately. If no combined command exists, run the applicable checks individually. Report the commands and results.
- **Planned build:** For an approved plan in a design doc or chat, follow `incremental-build` and report after each task. If the build drifts from an approved design doc, offer `design-doc` in record mode when the build finishes.

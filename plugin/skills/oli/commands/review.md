---
description: "Review the local branch against its base before opening a PR: bugs, risks, standards, tests, and drift from the design doc. Does not edit code."
argument-hint: "Design doc path (optional)"
---

Review the changes on the current branch before a pull request exists. Do not edit code.

1. Resolve the project's base branch using the `agentic-config` skill. Use existing local refs or the connected GitHub plugin for repository metadata. Keep the checkout as it is.
2. Review `git diff <base>...HEAD` plus any uncommitted changes, and the surrounding code.
3. Load `pr-review`. It applies the shared engineering principles, relevant language standards, and the code-quality rubric. For a local branch review:
   - the diff and the commit messages replace the PR title, description, and CI checks;
   - return only the Review Analysis section; skip the Review Draft and the AI disclosure footer.
4. Also load [telemetry](../../telemetry/SKILL.md) when the diff adds or changes tracing.
5. If a design doc is given or the commits tick its Build Steps, check each ticked step against its Done when. If the code drifted from the doc, add it to the findings and suggest `design-doc` record mode.
6. Stop with the review. When the developer authorizes specific fixes, use `tdd` before production edits for applicable defects. Run the project's format, lint, and test checks, and follow `incremental-build` for committing. Leave pushes and merges to the ship workflow and developer.

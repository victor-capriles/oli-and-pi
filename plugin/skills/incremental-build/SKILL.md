---
name: incremental-build
description: "Use when building an approved plan task by task: after a task-planning plan is approved, when a design doc has Build Steps with unticked tasks, or when the user says \"build it\", \"start building\", \"next task\", or runs /build. Implements one task at a time with its unit tests, runs the repository's quality checks and tests, checks the project's trace when the task has a Trace: line, commits once per task, and stops with a report when blocked."
---

# Build

## Overview

Build an approved plan one task at a time. Each task ends with its tests passing, the repo's checks green, and one commit. Never start a task before the previous one is committed.

## When to Use

- A plan from the `task-planning` skill was approved, in a design doc's Build Steps section or in chat.
- The user says "build it", "start building", "next task", or runs `/build`.

**When NOT to use:**

- There is no approved plan. Plan first with the `task-planning` skill.
- A small, clear change that fits in one session. Solve it directly.

## Boundaries

- **Always:** read the repo's `AGENTS.md` first; one commit per task; report after every task.
- **Ask first:** creating the branch; anything on the risky list under Blocked.
- **Boundaries:** commit to the feature branch only. Leave pushes and merges to the ship workflow and developer. Use existing local refs, stage named files, and treat credentials and `.env` as off-limits. Preserve the strength of the project's tests, lint, types, and coverage checks.

## Step 1: Prepare

1. Read the repository's `AGENTS.md`, README, or task configuration for its quality, test, and local-run commands.
2. Use the project's documented environment. If it uses the shared cross-repository setup, use `agentic-config` to locate related checkouts.
3. If the repository has a readiness check such as `inv doctor`, run it. Report blocking failures and include actionable warnings in the task report.

## Step 2: Branch

Resolve the base branch using `agentic-config`. When a new branch is needed, confirm the local base and preview the branch name. After approval, create it using the project's naming conventions.

Already on a branch made for this work → stay on it.

## Step 3: Build One Task

1. Read the task: Done when, Verify, Trace, Depends on, Files. Unclear → Blocked, with a question.
2. Load [Engineering principles](../engineering-principles/SKILL.md) before changing code. Load each language skill that applies to the code and tests, including mixed changes. Use [Go](../go/SKILL.md) for Go, [Python](../python/SKILL.md) for Python, [Rust](../rust/SKILL.md) for Rust, and [TypeScript](../typescript/SKILL.md) for TypeScript or TSX. Use [telemetry](../telemetry/SKILL.md) when changing tracing.
   For a new or changed HTTP API contract, use [API design](../api-design/SKILL.md) to check caller-visible behavior and select tests, including changes to defaults, permissions, or retries on existing routes.
3. For an explicit test-first request or a bug with a focused test or executable reproduction, load [Focused TDD](../tdd/SKILL.md) before editing the production code. Follow it through the before-and-after check.
4. Implement the code and tests using the repository's conventions. Change only what the task needs. Keep a "noticed but not touching" list for anything else.

## Step 4: Verify (up to 2 attempts)

1. The task's own Verify.
2. Inspect and run the project's combined quality command (e.g. `inv check-quality`, `pnpm run check`, or `make check`). Run any missing formatting checks, lint, type checks, and tests separately. If no combined command exists, run the applicable checks individually. Count the task's own verification toward these checks to avoid duplicate runs.
3. The trace check (Step 5), only when the task has a `Trace:` line.

Fix and rerun on failure. Still failing after 2 attempts → Blocked, with the last error.

## Step 5: Trace Check

1. Start the project's required services in dependency order using its documented local commands. Record which processes you start, and stop those processes if startup fails.
2. Send the documented test request through the entry point affected by the change. Record the trace or session ID.
3. Use [telemetry](../telemetry/SKILL.md) to read the trace through the project's documented command, configured backend integration, or available export.
4. Compare the trace with the `Trace:` line. ERROR or WARNING steps are not failures by themselves: a downstream agent can fail for reasons outside the task. Judge each one against the task.
5. Remove the temporary trace file produced by the check, if any, and stop the servers you started. Perform the same cleanup if a check fails.

If the trace is unavailable, report the session ID when known and ask for an export or a documented way to inspect it.

## Step 6: Commit

- One commit per task, in [Conventional Commits](https://www.conventionalcommits.org/) form, following the repo's recent `git log` style.
- Use [Unslop](../unslop/SKILL.md) on commit prose while preserving the repository's required commit format.
- Stage only the files you touched, by name.
- When the plan is in a design doc, tick the task's checkbox in the same commit.

## Step 7: Report and Pause

After every task, report:

```text
STATUS: DONE | BLOCKED
RESULT: <what now works>
BLOCKER: <what stopped you, if blocked>
QUESTION: <what you need from the developer, if anything>
EVIDENCE: <commands run and their result, commit hash>
```

When delegated by Oli, report after the assigned task and return control to Oli. Otherwise, follow the pause rules below.

| Situation | Pause |
|---|---|
| Plan in a design doc | At every checkpoint |
| Plan in chat | Only when blocked or at the end |

The developer can override either way.

## Blocked

Stop, report `STATUS: BLOCKED`, and end the turn when:

- a check still fails after 2 attempts;
- the task is unclear;
- the task needs a risky change: a migration, data deletion, a public API change not in the design doc, a new dependency, or anything touching secrets;
- a service credential required for the selected check has expired;
- `inv doctor` reports a FAIL;
- `inv up` reports a FAIL, such as a busy port or a server that never becomes healthy. Never change the port.

## Step 8: Finish

1. Report a summary of the commits and the "noticed but not touching" list.
2. Set the design doc status to `Implemented`, or `Implemented (Part A)` when only one part was built.
3. If the build drifted from the design doc, offer Record mode with the `design-doc` skill.

Never push. The developer opens the pull request.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "I'll write the tests after the next task" | A task without its tests is not done. Write them now. |
| "I'll commit several tasks together" | One commit per task keeps each change reviewable and easy to revert. |
| "The lint error is not mine, I'll add an ignore" | That lowers the bar. Fix it, or note it and stop. |
| "The trace has an ERROR, so the task failed" | Downstream failures can be normal. Judge them against the `Trace:` line. |
| "This nearby code also needs fixing" | Add it to the "noticed but not touching" list. |

## Red Flags

- Working on the base, default, or another protected branch.
- More than one task in a commit, or files staged with `git add -A`.
- A third attempt at the same failing check.
- Servers or the temporary trace file left behind after a trace check.
- Changing files the task does not list without saying why.

## Verification

- [ ] Every task is committed on its own, with its tests, on a work branch.
- [ ] The project's applicable formatting, lint, type checks, and tests passed before each commit.
- [ ] Applicable test-first tasks report the failing-before and passing-after result or the closest check available.
- [ ] Every task with a `Trace:` line had its trace checked, and the servers and temporary file were cleaned up.
- [ ] Ticked checkboxes match the commits.
- [ ] The final report lists the commits and the "noticed but not touching" items.

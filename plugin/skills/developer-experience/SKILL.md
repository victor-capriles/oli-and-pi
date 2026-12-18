---
name: developer-experience
description: "Use when setting up, standardizing, or repairing a repository's local developer workflow. Cover dependency setup, formatting, lint, type checks, tests, and service commands such as doctor, up, and down."
---

# Developer experience

Give developers and agents documented commands they can run to set up the project, verify changes, and manage local services. Put workflow decisions in the repository's tasks or scripts so the same command behaves consistently.

## Start with the repository

Read `AGENTS.md`, the README, task definitions, and CI. Identify the supported setup, the commands contributors already use, and what the requested change needs.

1. Extend the existing runner when it already covers part of the workflow. Use the project's established command names.
2. For a Python project that needs a runner, use the [Python and Invoke recipe](./references/python/invoke.md) with the project's chosen environment.
3. For a Node.js TypeScript project that needs a runner, use the [TypeScript recipe](./references/typescript/workflow.md) with package scripts.
4. For other projects that need a runner, use the [Make recipe](./references/make/workflow.md). Keep targets thin and put multi-step workflow logic in checked-in scripts or code.

Document dependency setup, everyday commands, and what to run before opening a PR. Use existing checks in CI where practical so local results are easy to reproduce.

## Command behavior

| Operation | Expected behavior |
| --- | --- |
| `format` | Apply the project's formatter. This can change files. |
| `check` or `check-quality` | Check formatting, lint, run configured type checks, then run the default test suite once. Leave source files unchanged and exit nonzero on the first failure. |
| `lint` | Run focused lint checks when the repository exposes a separate task. |
| `test` | Run the documented default test suite and return its result. |
| `doctor` | Report local readiness with actionable diagnostics. Exit nonzero for blockers. |
| `up` | Check required services, start this repository's service on its documented port, and wait until it is healthy. An already healthy service reports that it is running. On startup failure, clean up the process started by that attempt and point to its logs. |
| `down` | Stop the process managed by `up`. Report when it is already stopped or when a service started elsewhere is still running. |
| `trace` | For projects with tracing, read the trace for a supplied request or session ID. |

Implement service commands for repositories that run a local service. A required service that is offline can be a warning in `doctor` and should block `up` before it starts a process. Point the developer to the dependency's documented startup command. Use the local-run templates for [Python with Invoke](./references/python/local-run.md), [TypeScript with package scripts](./references/typescript/local-run.md), or [Make](./references/make/local-run.md).

## Verify the workflow

Run the documented quality command and any checks or tests it omits. For a service, run `doctor`, verify that the second `up` reports the existing process, and verify that a second `down` reports that it is stopped. Check that `up` fails before starting the service when a required dependency is offline. Exercise the affected entry point, using the calling app for integration behavior.

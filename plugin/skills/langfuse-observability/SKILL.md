---
name: langfuse-observability
description: "Use when instrumenting a project with Langfuse or debugging a Langfuse trace. Helps choose observation APIs and types, and inspect a trace for failures or missing context."
---

# Langfuse Observability

Use this skill when the user asks about Langfuse tracing, instrumentation, spans, generations, agents, tools, guardrails, evaluators, embeddings, or observation naming while working in a repository.

## Primary Rule

Check the project's installed SDK version and the matching Langfuse documentation before relying on version-specific signatures. Use a project trace command, a supplied trace export, or a connected Codex plugin that can read the trace.

## Response Workflow

1. Decide whether the user is tracing a whole function, creating an active observation block, or creating a manual observation.
2. Recommend one primary pattern and explain why it fits better than the nearby alternatives.
3. Choose the most specific `as_type` that matches the work being traced. Prefer the specialized type over a generic `span` when the semantics are clear.
4. Keep examples small and repository-agnostic unless the user provides local conventions that must be preserved.
5. If a repository already has its own tracing taxonomy or decorator ordering, combine this skill with that repository guidance instead of inventing a new local standard.

## Core References

- [Pattern selection](./references/pattern-selection.md)
- [Observation types](./references/observation-types.md)
- [Reading a trace](./references/reading-a-trace.md): when debugging a trace

---
name: telemetry
description: "Use when adding, debugging, or verifying application traces or LLM observability. Helps choose instrumentation, carry trace context across services, and verify traces in the project's configured backend."
---

# Telemetry

Identify the request path or debugging question. Read the project's existing instrumentation, backend and exporter configuration, naming conventions, and trace commands. Check the installed SDK version and matching documentation before relying on version-specific APIs.

## Choose instrumentation

- Extend the project's existing instrumentation and backend when they can answer the question.
- For a new distributed request path, use OpenTelemetry with the project's exporter and W3C Trace Context for HTTP.
- For a request to add LLM observability where the project has no existing solution, consider Langfuse for model generations, tool calls, or evaluations. When a project uses both OpenTelemetry and Langfuse, attach LLM observations to the active trace context and verify how the configured backend correlates them.

## Capture and verify

1. Instrument the operations that help explain the outcome, latency, or failure. Reuse spans from existing instrumentation to avoid duplicates and follow the project's naming conventions. Capture payloads only when needed and allowed by the project's data policy.
2. Exercise the affected entry point with the documented request. Use the project's trace command, configured backend integration, or a supplied export to follow the request's trace or session ID.
3. Check that the relevant spans appear with expected parents or links, durations, and error details. If the task has a `Trace:` line, compare the observed trace with that expectation and report any evidence you could not verify.

## OpenTelemetry references

- [Pattern selection](./references/opentelemetry/pattern-selection.md) for SDK setup and automatic or manual instrumentation.
- [Spans and context](./references/opentelemetry/spans-and-context.md) for span kinds and propagation across HTTP and queues.
- [Reading a trace](./references/opentelemetry/reading-a-trace.md) for verifying request paths and troubleshooting missing spans.

## Langfuse references

- [Pattern selection](./references/langfuse/pattern-selection.md) for whole functions, scoped blocks, and manual observations.
- [Observation types](./references/langfuse/observation-types.md) for choosing the most specific `as_type`.
- [Reading a trace](./references/langfuse/reading-a-trace.md) for inspecting the observation tree and investigating failures.

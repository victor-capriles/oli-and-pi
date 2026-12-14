# Reading a Trace

Get the trace with the repo's `inv trace --trace <id>` (or `--session <id>`). Without
`inv trace`, ask the developer for a JSON export path. Never ask for Langfuse keys in chat.

## 1. Map it

List the observation tree: name, type, status, duration, and any error or warning.

## 2. Look for anomalies

- Errors: observations with ERROR level, an exception, or a status message.
- Slow steps: a duration far above its siblings or earlier runs of the same step.
- Missing or wrong output: empty output, or an output that doesn't match the input.
- Guardrail failures.
- Token usage: a generation far above or below what is normal for it.
- Broken tree: orphaned spans, or spans under the wrong parent (often a context lost
  across `async` or `yield`; see [pattern selection](./pattern-selection.md)).
- Duplicates: the same span repeated, or more spans than the code creates.

## 3. Rule out the environment first

Before changing the code, check credentials (401/403), service access, a downstream
agent that is down, and rate limits. An ERROR in a downstream agent is not a bug in this
repo by itself.

## 4. Report

Name the observations involved, the evidence (status, message, duration), and the likely
cause. If the trace doesn't show enough, say what is missing instead of guessing.

# Langfuse Observability — When to Use Each Pattern

Choose the narrowest pattern that matches the thing you want to record. The goal is to make traces readable without adding unnecessary ceremony.

See [Langfuse instrumentation](https://langfuse.com/docs/observability/sdk/instrumentation) for the SDK patterns.

## 1. `@observe` decorator

**When:** Tracing an entire function or method boundary — inputs, outputs, timing, and errors — without changing the function's internal logic.

**Why:** Zero boilerplate. Langfuse captures the function boundary automatically, which makes it the best default for units of work that already have a clean function boundary.

**Typical examples:** Agent node `run()` methods, request handlers, classifiers, helpers that return a value you want logged.

```python
from langfuse import observe

@observe(as_type="agent", name="multi-agent-executor")
async def run(self, ctx):
    ...
```

## 2. `start_as_current_observation()` context manager

**When:** Creating a root span or inline observation block that should become the active context for nested work.

**Why:** This is the primary way to create an observation while updating the active context. It closes automatically even on exceptions, and any observations created inside the block inherit it as their parent.

**Typical examples:** Starting a request pipeline trace, wrapping a branch resolution block, or capturing inline metadata around work that will create child observations.

```python
from langfuse import get_client

langfuse = get_client()
with langfuse.start_as_current_observation(
    as_type="span",
    name="parallel-executor.branch_resolution",
    input={"source": branch_source, "branch_count": count},
):
    pass
```

## 3. `start_observation()` manual span

**When:** Creating an observation that needs explicit lifecycle control, spans non-contiguous code, runs in parallel to the main flow, or should not become the active context.

**Why:** You get an observation object without changing the current active context. That makes it a better fit for side tasks, long-lived operations, or observations whose start and end are determined in different parts of the code. You must call `.end()` yourself.

**Typical examples:** Conditional guardrails, side tasks, fallback paths, or operations that should be attached to the trace without becoming the active parent for subsequent work.

```python
from langfuse import get_client

langfuse = get_client()
obs = langfuse.start_observation(
    name="guardrail.press_site_mismatch",
    as_type="guardrail",
    level="WARNING",
    input={...},
)
obs.update(output={...})
obs.end()
```

## Quick Decision Guide

| Question | Pattern |
| --- | --- |
| Tracing a whole function? | `@observe` decorator |
| Need a block or root span to become the active context and parent nested work? | `start_as_current_observation()` context manager |
| Need explicit lifecycle control or work that should not become the active context? | `start_observation()` manual observation |

## Selection Notes

- Prefer `@observe` when the work already has a clear function boundary.
- Prefer `start_as_current_observation()` when you need active context, automatic cleanup, or nested children inside the block.
- Prefer `start_observation()` when lifecycle is non-contiguous, the work is parallel or side-path, or the observation should not become the active context.
- Condition alone is not the main reason to choose `start_observation()`. The deciding factor is whether you need manual lifecycle control or non-active-context behavior.
- Remember to call `.end()` on manual observations.
- If you are unsure between a generic inline span and extracting a helper function, choose the option that makes the trace easier to read and the code easier to maintain.

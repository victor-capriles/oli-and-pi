---
name: engineering-principles
description: "Guide code design, implementation, and review across languages. Use when choosing an interface, simplifying a change, fixing a bug, verifying behavior, or designing a migration or retryable operation."
---

# Engineering principles

Start from the current requirement and the behavior existing callers rely on. Use the rows that apply to the change. When a linked row applies, read its reference before designing or reviewing that part of the change. Use the project's own conventions and language guidance for implementation details.

| Principle | When to apply it | What to check |
|---|---|---|
| **Laziness Protocol** | Choosing an implementation or reviewing a diff | Prefer the smallest complete change. Reuse an existing helper when it owns the same rule. Give each new layer, flag, and fallback a present use. |
| **Subtract Before You Add** | Extending an existing path | Look for obsolete branches, duplicate checks, and pass-through wrappers in scope. Confirm the affected callers, remove what is safe to remove, and check the simpler path before extending it. |
| **Minimize Reader Load** | Adding indirection, branching, or state | Follow one real caller. Check where each decision lives and what state a reader must remember. Keep helpers that name an operation, own an invariant, or make the caller easier to follow. |
| [**Boundary Discipline**](./references/boundary-discipline.md) | Data crosses a system or trust boundary | Follow one input from its source to the first business decision. Identify where its shape is checked and what the receiving code can rely on. |
| [**Design Predictable APIs**](../api-design/SKILL.md) | Designing, changing, or reviewing an HTTP API contract | Trace the caller's success and failure paths. Check compatibility, side effects, and recovery. |
| [**Foundational Thinking**](./references/foundational-thinking.md) | Introducing an interface, data model, or mutable state | Sketch one real caller first. Name the states and access patterns it needs, and who owns the decision or state. |
| [**Prove It Works**](./references/prove-it-works.md) | Verifying a claim about a change | Exercise the affected behavior and inspect the result. For a refactor, capture the behavior beforehand and run the same check afterward. |
| **Fix Root Causes** | Debugging an observed failure | Capture the failure, trace the mechanism, and fix it where it originates. Rerun the same reproduction after the change. |
| [**Migrate Callers Then Delete Legacy APIs**](./references/migrate-callers.md) | Replacing an internal API | Inventory callers, migrate them to the new contract, and remove the superseded path when the compatibility requirements allow it. |
| [**Make Operations Idempotent**](./references/idempotency.md) | Adding a retryable write or resumable operation | Check replay and each point where work becomes durable. Reconcile existing state before attempting another write. |

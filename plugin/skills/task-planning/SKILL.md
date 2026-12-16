---
name: task-planning
description: "Use when breaking agreed work into ordered, session-sized build steps before implementation: after a design doc proposal is accepted, after interview-me confirms an intent that needs several steps, or when the user says \"plan it\", \"break this down\", or runs /plan. Writes vertical tasks with done-when, verify, dependencies, and files into the design doc's Build Steps section, or into chat when there is no design doc, then stops for approval."
---

# Plan

## Overview

Turn agreed work into a short ordered list of tasks that can each be built, tested, and checked in one focused session. The plan is read later by whoever builds it, task by task, and each checkbox is ticked when its Done when is met.

Planning is read-only. No code is written until the plan is approved.

## When to Use

- A design doc proposal has been accepted.
- An intent is confirmed and the work is clear but has several steps.
- The user says "plan it", "break this down", or runs `/plan`.

**When NOT to use:**

- Small, clear changes that fit in one session. Solve them directly.
- The approach is not agreed yet. Write or finish the proposal first with the `design-doc` skill.

## Step 1: Read

Read the accepted design doc or the confirmed intent, then the code it affects: existing patterns, tests, and the modules each change touches. Note dependencies between changes and the risky parts.

If the proposal has an existing Build Steps section with ticked or in-progress tasks, do not rewrite them. Add to the plan or ask before changing it.

## Step 2: Slice Vertically

Each task delivers one working, testable outcome through every layer it needs. Tests and observability are part of the task, never separate tasks.

Bad, split by activity:

```
1. Implement deterministic mapping
2. Test deterministic mapping
3. Add tracing to deterministic mapping
4. Implement AI mapping
```

Good, split by outcome:

```
1. Deterministic mode returns mappings for the sample order (with tests and trace)
2. AI mode returns suggestions for the sample order (with tests and trace)
```

Split a task again when:

- its title needs "and";
- it touches more than about five files;
- it spans two independent subsystems;
- its Done when needs more than three checks.

## Step 3: Write Tasks

Use this format for every task:

```markdown
- [ ] 1. <outcome, not activity>
      Done when: <observable check>
      Verify: <test command or manual check>
      Trace: <what the project's trace must show after the test request>
      Depends on: <task numbers or "none">
      Files: <likely files>
```

Done when describes what someone can observe, not the code that was written. Verify names the exact command or check that proves it.

Trace is optional. Add it when the task changes what happens during a real request and the project can capture a trace. Describe the observable expectation, for example `Trace: the checkout workflow calls the inventory service with the selected item ID`. The `incremental-build` skill runs the project's test request and checks the trace using the project's configured tools.

## Step 4: Order and Checkpoint

- Satisfy dependencies first.
- Put risky or uncertain tasks early, so problems surface before most of the work is done.
- Every task leaves the system working: tests pass after each one.
- Add a checkpoint after every two or three tasks:

```markdown
- Checkpoint after 1-3: full test suite passes; <end-to-end check>
```

If the design doc splits the work into parts (Part A, Part B), group the tasks under those parts.

## Step 5: Write the Plan

| Situation | Where the plan goes |
|---|---|
| Accepted design doc exists | The doc's **Build Steps** section |
| No design doc | The chat |

If planning shows that work without a doc needs more than one PR, or reveals a decision between approaches, stop and suggest a design doc with the `design-doc` skill.

If planning shows that the accepted design is wrong, update the design doc first, then plan.

## Step 6: Present and Stop

Show the plan, list any risks or open questions found while reading, and ask for approval. **End the turn.** Do not start building in the same turn.

When the developer asks for tracker items after approving the plan, use `issue-tracking` and its subtask reference. Use the task outcome as the summary and Done when as the completion check. Preview the parent, destination, and items before creating them.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "Testing is its own task" | A task without its tests is not done. Put the tests inside it. |
| "The tasks are obvious" | Write them down anyway. Written tasks expose hidden dependencies and survive between sessions. |
| "One big task is simpler" | Big tasks fail late and are hard to review. Split until each fits one session. |
| "I'll fix the plan as I build" | Update the plan or design doc first, then build from it. |

## Red Flags

- Tasks named after activities: implement, test, add tracing.
- A task without Done when or Verify.
- Rewriting ticked or in-progress tasks without asking.
- Writing code during planning.
- No checkpoints in a plan with more than three tasks.

## Verification

- [ ] Every task is an outcome, with Done when, Verify, Depends on, and Files, and a Trace line when it changes what a real request does.
- [ ] No task needs "and" in its title or touches more than about five files.
- [ ] Risky tasks come first and checkpoints follow every two or three tasks.
- [ ] The plan is in the design doc's Build Steps section, or in chat when there is no doc.
- [ ] The developer approved the plan before any code was written.

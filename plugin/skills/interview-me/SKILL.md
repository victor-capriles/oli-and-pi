---
name: interview-me
description: "Clarify a work item, GitHub issue or PR, project document, pasted message, or idea. Read the source and repository before asking questions. Use for /spec or when the developer asks to be interviewed about a change."
---

# Interview Me

## Overview

Requests often arrive as one line: "build a schema mapping service", "make the export faster", "fix the onboarding flow". The person who wrote the request is never in the chat. The developer is. This skill turns a vague request into a confirmed intent by:

1. Reading everything that can be read before asking anything.
2. Deciding whether an interview is needed. Often it is not, and the agent should just solve the problem.
3. When it is needed, asking the developer a short set of generic questions.
4. Marking what the developer cannot answer, so it becomes an open question instead of a hidden guess.

Not everything can be known up front. The goal is a clear starting point with the unknowns named, not a complete specification.

## When to Use

- A work item, GitHub issue, or PR description is vague.
- The developer pastes a message, email, or meeting notes.
- The developer describes a rough idea and asks what to build.
- The user says "interview me", "grill me", or "before we start".
- `/spec` runs on a request.

**When NOT to use:**

- Pure information questions ("how does X work?", "what does this code do?").
- Mechanical changes: renames, typos, formatting, file moves.
- Non-interactive runs (CI, scheduled jobs, autonomous loops). There, list what is missing as blockers instead of asking.

## Step 1: Read First

Never ask what you can read. Gather the source and the surrounding context before the first question.

| Source | How to read it |
|---|---|
| Work item | Use `issue-tracking` to identify the relevant connected Codex plugin and read the supplied item. |
| GitHub issue or PR | Use the connected GitHub plugin. If the read is unavailable, ask for the relevant description or diff. |
| Trace ID | Follow [telemetry](../telemetry/SKILL.md) and use the project's trace command, configured backend integration, or an export. Ask for the ID or source repository when needed. |
| Project documentation | Use `docs-reader` to open a local document or read through the relevant connected Codex plugin. |
| Chat, email, or meeting notes | Read the supplied text or use the connected plugin for the named source when available. |
| Idea in chat | The conversation itself |

Then scan the repository for related context: existing design documents, a roadmap or todo file, the README, and the code areas the request mentions.

## Step 2: Gate

Decide whether to interview. Try to state, in one sentence each:

- **What is wanted**: the change or outcome.
- **How to check it is done**: an observable result.

| Decision | When | What to do |
|---|---|---|
| **Solve it** | Both sentences are backed by the source or the repository. Typical cases: a bug with reproduction steps, an error with a stack trace, a small well-defined change. | Show the assumptions block below, offer to proceed, and end this skill. |
| **Interview** | Either sentence is a guess, or the request is a new capability, or it says "improve" or "make better" without a measure. | Go to Step 3. |

The developer can override either way: "just do it" skips the interview, "interview me" forces it.

Assumptions block for the solve path:

```
WHAT I UNDERSTAND: <one sentence>
DONE WHEN: <one observable result>
ASSUMING:
1. <assumption>
2. <assumption>
-> Correct me now, or I'll proceed with these.
```

## Step 3: Interview

Ask at most five questions. They are generic on purpose: they work in any repository and never ask about implementation. Solution questions such as algorithms, libraries, or architecture belong in the design document, not here.

| # | Question |
|---|---|
| 1 | **Who** is affected by this, or will use the result? |
| 2 | **What is the problem today**, and why does it matter now? |
| 3 | **How will we know it is done?** Describe something observable, not the code. |
| 4 | **What limits must we respect?** Deadlines, systems it touches, things we cannot change. |
| 5 | **What is out of scope** for this first version? |

Rules:

- **One question per message.** Wait for the answer before asking the next one.
- **Attach a guess and its source** to every question:

  ```
  Q: Who will use the result?
  GUESS: The onboarding team, through the Connections table.
  SOURCE: ticket title / repo / my guess
  ```

- **Skip** any question the source or the repository already answers. Report those answers in the summary instead.
- **Every item ends in one of two states:**
  - **Known**: the developer answered it.
  - **Unknown**: nobody in the chat knows yet; record how to find out (experiment, prototype, measurement, or someone to ask).
- "I don't know" is a complete answer. Record it as Unknown and move on.
- **Stop** when every item has a state, or after five questions, whichever comes first.

## Step 4: Output

Write back the intent summary and ask the developer to confirm or correct it:

```
INTENT
- Who:          <answer>                          [Known | Unknown]
- Problem/why:  <answer>                          [...]
- Done when:    <observable result>               [...]
- Limits:       <answer>                          [...]
- Out of scope: <answer>                          [...]
- Assumptions:  <what the agent is assuming>
- Unknown:      <item> -> how we will find out

Yes / no / refine?
```

"Sounds good" or "whatever you think" is not confirmation. Ask once more: "Anything you would change?"

## Step 5: Hand Off and Stop

After the developer confirms, apply the "Does This Need a Design Doc?" check from the `design-doc` skill and offer the matching path:

- **Needs a doc**: offer to write a proposal with the `design-doc` skill. Unknowns become open questions or experiments.
- **No doc**: offer to solve it, or to plan the steps in chat first with the `task-planning` skill if it has several.
- If the developer wants a tracker item, use `issue-tracking` and its story reference.

**End the turn.** Do not start the design document, plan, or code in the same turn as the confirmation.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "The ticket is clear enough" | If you cannot state done-when in one observable sentence, it is not. |
| "I'll ask everything at once to save time" | Batched questions get skimmed. One at a time, each with a guess. |
| "I need to know the approach first" | Approach questions belong in the design document. Ask about the problem here. |
| "The developer must know the answer" | Often nobody in the chat does. Record it as Unknown with how to find out, and move on. |
| "We need full certainty before starting" | Name the unknowns and how to find them out. That is enough to start. |

## Red Flags

- Two or more questions in one message.
- A question without a guess or source.
- Asking about implementation, libraries, or architecture.
- Asking something the ticket or repository already answers.
- More than five questions.
- Interviewing when the gate said solve it, or solving when the gate said interview.
- Starting the design document or code in the same turn as the confirmation.

## Verification

- [ ] The source and related repository context were read before the first question.
- [ ] The gate decision was stated: solve it or interview.
- [ ] Questions were asked one at a time, each with a guess and source.
- [ ] No question asked about implementation.
- [ ] Every item has a state: Known or Unknown.
- [ ] The developer explicitly confirmed the intent summary.
- [ ] The turn ended after confirmation.

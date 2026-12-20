---
name: design-doc
description: "Use when creating, updating, or reviewing design documents. Proposal mode before implementation (problem, done-when, assumptions, unknowns, approach, then stop for approval); record mode after implementation (what was built and how it differed from the plan); review mode to check an existing doc. Use after interview-me, when running /spec, or when asked to write, update, version, or review a design doc."
---

# Design Documents

## Overview

A design document has three jobs at different times: agree on what to build before coding, record what was actually built afterwards, and let others check either one. This skill covers all three as modes that share one status line and one set of rules.

## Does This Need a Design Doc?

Write a proposal only when at least one of these is true:

1. **Real decision**: two or more workable approaches with trade-offs worth recording.
2. **Contract change**: an API, data schema, message format, or anything other teams depend on.
3. **New component or capability**: not a change to an existing one.
4. **More than one PR** to reach done.

If none apply, do not write a doc:

| Work | Path |
|---|---|
| Small and clear | Solve it, stating assumptions |
| Clear, but several steps | Plan the steps in chat with the `task-planning` skill, then build |
| Any check above is true | Proposal, then plan, then build |

The developer can override either way: "write a design doc" or "no doc". Record and review modes are not affected by this check.

## Pick the Mode

| Situation | Mode | Template |
|---|---|---|
| No code yet, or the approach is not agreed | **Proposal** | [proposal-template.md](./references/proposal-template.md) |
| Code exists or has shipped | **Record** | [record-template.md](./references/record-template.md) |
| Asked to check or review an existing doc | **Review** | [review-checklist.md](./references/review-checklist.md) |

When the design introduces or changes an HTTP API contract, use [API design](../api-design/SKILL.md) to describe the affected caller, expected response, failure recovery, and compatibility impact.

If the request is vague and nobody has stated who it is for or how to know it is done, run the `interview-me` skill first. Its intent summary fills the proposal's Problem, Done when, Out of scope, Assumptions, Unknowns, and Open questions.

## Status Lifecycle

Every design doc starts with a status line directly under the title:

```markdown
# [Feature Name]

> **Status: Proposed.** [Links to previous version, related docs, roadmap step, issue.]
```

| Status | Meaning |
|---|---|
| `Proposed` | Draft waiting for approval. No implementation yet. |
| `Accepted` | Approved. Implementation may start. |
| `Implemented` | Built. The doc is now a record. |
| `Implemented (Part A)` | Partly built. Name the parts that remain. |
| `Superseded by <topic>-vN` | Replaced by a newer version. Link to it. |

## Location and Naming

- Look for an existing design-doc folder first (for example `docs/design_docs/`). Create one only when the repository has none, and follow the repository's existing documentation layout.
- Name files `<topic>.md`. When the approach changes substantially, create `<topic>-v2.md` instead of rewriting history, mark the old doc `Superseded by <topic>-v2`, and link both ways.
- Search for an existing doc on the same topic before creating a new one.

## Proposal Mode

1. Read the source request, the intent summary if there is one, and the related code.
2. Fill the [proposal template](./references/proposal-template.md). Remove sections that do not apply; keep Done when, Out of scope, and Open questions.
3. Before showing the draft, check it against the [review checklist](./references/review-checklist.md) and fix what fails.
4. Show the draft and list the open questions.
5. **Stop the turn.** Do not plan tasks or write code until the developer approves. On approval, set the status to `Accepted`; the `task-planning` skill then fills the Build Steps section.

## Record Mode

1. Start from the proposal when one exists; otherwise create a new doc.
2. Fill the [record template](./references/record-template.md). Begin with "Changes From Proposal", even if the answer is "None".
3. Describe what the code does now, not what was planned. Check names, files, and signatures against the code.
4. Before showing the draft, check it against the [review checklist](./references/review-checklist.md) and fix what fails.
5. Set the status to `Implemented` or `Implemented (Part X)`.

## Review Mode

Apply the [review checklist](./references/review-checklist.md). Compare the doc with the code, classify each finding as blocking or suggestion, and propose a fix for each. Do not edit the doc unless asked.

## Keeping It Alive

If implementation shows the plan is wrong, update the doc before continuing: change the affected sections and note the change, or create a new version when the approach changes substantially. A doc that disagrees with the code is worse than no doc.

## Shared Rules

- Use [Unslop](../unslop/SKILL.md) before showing proposal or record prose. Keep acceptance criteria, constraints, and open decisions explicit.
- Remove sections that do not apply; add sections the feature needs, such as "Performance Impact" or "Security Considerations".
- Code blocks show key patterns only, not full files.
- Do not use emojis.
- Link related docs, previous versions, and the roadmap step or issue.

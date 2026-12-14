# Proposal Template

Use this template in proposal mode, before implementation. Keep it short: a reviewer should be able to read it and say "yes" or "change X". If the `interview-me` skill ran first, fill the sections from its intent summary as noted in the comments.

```markdown
# [Feature Name]

> **Status: Proposed.** [Links: previous version, related design docs, roadmap step, or work item.]

## Problem

<!-- From the intent summary: Who + Problem/why -->

[Who is affected, what is wrong or missing today, and why it matters now.]

- [Specific issue 1]
- [Specific issue 2]

Impact if not solved: [one or two sentences]

## Goal and Done When

<!-- From the intent summary: Done when, rewritten as testable checks -->

1. [Outcome 1, phrased as a check: "X returns Y for input Z"]
2. [Outcome 2]
3. [Outcome 3]

## Out of Scope

<!-- From the intent summary: Out of scope -->

- [Item] - [reason]
- [Item] - [reason]

## Assumptions

<!-- From the intent summary: Assumptions, plus anything found in the code -->

1. [What we are betting is true, and how we would notice if it is not]
2. [...]

## Unknowns and How to Find Out

<!-- From the intent summary: Unknown -->

| Unknown | How to find out | Decides |
|---|---|---|
| [What is not known yet] | [Experiment, prototype, measurement, or person to ask] | [Which choice depends on it] |

## Approach

[High-level strategy in a few sentences. Show at most one key snippet. Name the alternatives considered and why they were not chosen.]

## Affected Areas

- `[module or file]` - [what changes]
- `[module or file]` - [what changes]
- [External systems, contracts, or endpoints touched]

## Ask First

[Changes in this feature that need explicit approval before doing them: changing an API contract, adding a dependency, changing a data schema, removing behavior. Write "None" if there are none.]

## Open Questions

<!-- From the intent summary: Unknown items that need someone's answer -->

- [ ] [Question] - owner: [person or team]
- [ ] [Question] - owner: [person or team]

## Build Steps

<!-- Filled by the task-planning skill after the proposal is accepted. In the proposal, only name the parts if the work should ship in pieces (Part A, Part B) with a build order; otherwise leave empty. -->
```

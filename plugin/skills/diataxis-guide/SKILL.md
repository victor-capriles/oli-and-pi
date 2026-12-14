---
name: diataxis-guide
description: "Use when creating, rewriting, organising, auditing, or reviewing technical documentation with Diataxis. Apply it to tutorials, how-to guides, reference documentation, explanations, documentation information architecture, and mixed-purpose pages, even when the user does not name Diataxis. Do not confuse with technical docs guideline."
---

# Diataxis Documentation Guide

Use Diataxis to match documentation to the reader's immediate need. It is a guide for making useful local improvements, not a mandate to impose four empty top-level sections on every documentation set.

## Read First

- For classification, writing principles, and documentation-set planning, read [the framework guide](./references/framework.md).
- For a focused content review or final quality pass, read [the review checklists](./references/review-checklists.md).

## Core Model

Choose the document type from the reader's need, rather than its current heading or the underlying product feature:

| Reader need | Documentation type | Primary orientation |
| --- | --- | --- |
| Learn through a guided experience | Tutorial | Learning and practical action |
| Accomplish a known task or solve a problem | How-to guide | Goal and practical action |
| Look up exact facts about a product | Reference | Information and product structure |
| Understand context, trade-offs, or reasons | Explanation | Understanding and concepts |

When a page serves more than one of these needs, do not try to balance them within one narrative. Keep one dominant purpose and move the other material into a linked document or clearly proposed companion document.

## Workflow

1. Establish the reader, their immediate need, their likely experience level, and the desired result. Ask a concise clarifying question when the intended reader or outcome is genuinely ambiguous.
2. Classify the requested content using the core model. State the chosen type and rationale when the task involves a review, an audit, a mixed page, or an unclear request.
3. Use the applicable route below. Preserve established project conventions unless they conflict with the reader's need.
4. Verify that the result remains accurate, has one dominant purpose, and directs readers to related material instead of duplicating it.

## Create or Revise Documentation

Use [Unslop](../unslop/SKILL.md) on the draft while preserving its reader goal, required steps, citations, and examples.

Start with the chosen documentation type, then draft for that purpose alone.

- **Tutorial:** create a reliable learning path from a clear starting point to an achievable result. Use small concrete steps, show expected results, and tell the learner what to notice. Minimise theory, alternatives, and exhaustive options; link to them instead.
- **How-to guide:** begin with the real-world goal or problem. Assume basic competence, provide an adaptable sequence of actions and decisions, and remove teaching, background discussion, and unrelated completeness.
- **Reference:** describe the product neutrally and precisely. Follow the product's conceptual structure, use repeatable headings and terminology, and include concise examples only when they clarify usage.
- **Explanation:** answer a bounded why or how-it-fits-together question. Supply context, reasoning, consequences, alternatives, and perspective without turning the page into instructions or a parameter catalogue.

For substantial drafting work, present the result in this order unless the user requests a different format:

1. `Type and audience`: the selected Diataxis type, reader, and assumed prerequisite knowledge.
2. `Draft`: the document or revision.
3. `Related material`: links or proposed follow-up documents only where another reader need is deliberately out of scope.
4. `Validation notes`: factual assumptions, commands or examples that need execution, and any unresolved source material.

## Review Existing Documentation

Review the page against its intended reader need before commenting on wording. Report the highest-value findings first and keep the review actionable.

For each significant finding, include:

- `Mismatch`: the material that serves a different documentation type or fails the selected type.
- `Reader impact`: what becomes harder for the reader to learn, accomplish, find, or understand.
- `Recommendation`: the smallest concrete change, including whether to remove, move, split, rewrite, or link the material.

Do not call a document weak merely because it omits material belonging to another Diataxis type. A reference page can be excellent without a walkthrough; a how-to guide can be excellent without explaining the system design.

## Plan or Audit a Documentation Set

Use an incremental audit rather than designing a full taxonomy in the abstract.

1. Choose a representative page, a known pain point, or the next documentation change already in progress.
2. Record its reader need, its current or intended type, the main mismatch or gap, and one smallest useful next action.
3. Identify missing companion material only when a real reader need is unsupported. Do not create placeholder sections simply to fill all four categories.
4. Make or propose the local improvement, then repeat from the next evidence-based opportunity.

For a set-level report, use a compact table with `Content`, `Reader need`, `Current type`, `Issue or gap`, and `Next action`. Separate confirmed gaps from speculative future improvements.

## Quality Boundaries

- Keep tutorials distinct from how-to guides: tutorials build capability; how-to guides help capable readers complete a task.
- Keep reference distinct from explanation: reference establishes reliable facts; explanation interprets and connects them.
- Prefer links over repeated content when another type is needed.
- Do not invent factual details to complete a document. Mark unknown prerequisites, behaviours, limits, and example output for verification.
- Test runnable instructions or examples when the environment makes that possible. A tutorial especially needs evidence that its promised results can be reproduced.

## Source and Freshness

This skill is a practical summary of the Diataxis framework. Treat [diataxis.fr](https://diataxis.fr/) as the canonical source. Consult it when a task depends on precise or newly updated framework guidance; summarise and adapt the ideas rather than reproducing source text wholesale.

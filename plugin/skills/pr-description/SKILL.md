---
name: pr-description
description: "Use this skill when preparing or revising the author-side pull request title and body after implementation work is finished. Use it to create good PR content for opening or updating a PR, not for reviewing the code diff or publishing reviewer feedback."
---

# Pull Request Description

Use this skill to draft the author-side PR title and PR body before creating or updating a pull request. The goal is to give reviewers enough context to understand the intent, validation, documentation impact, and risks quickly, while also leaving a concise customer-facing summary that a product owner can reuse when drafting release notes. This skill complements `pr-review`; it does not replace code review.

Write every PR description following the structure below. All eight sections are mandatory. For small changes, one-liners are acceptable.

## Title

Use plain language. The title should be a concise summary that stands alone in a list of PRs.

**Good:** "Migrate device identification from model names to serial-first resolution"
**Bad:** "Fix stuff", "Phase 3", "Updates"

## Structure

This PR contains the following changes:

### What

One or two sentences summarizing the change. A reader should understand the PR without opening the diff.

### Why

The problem or motivation. What was broken, missing, or suboptimal? What happens if this isn't done?

### How

Approach and key decisions. Group by logical phase or component when the change spans multiple areas. Include a brief "areas affected" note when the change touches multiple modules or layers.

### Testing

How the change was validated. Include:
- Unit / integration tests added or updated
- Manual or runtime validation performed (e.g., smoke tests, CLI runs)
- Full suite status (e.g., `inv test` passing)
- Any meaningful validation gaps or why no additional tests were added, if relevant

### Documentation

State whether README, API docs, operational docs, prompts, runbooks, or other user-facing/internal docs were updated. If no doc changes were needed, say that explicitly and briefly explain why.

### Breaking Changes / Risks

What reviewers should watch for. Known limitations, edge cases, temporary trade-offs, or follow-up work. Write "None" if there are no risks — do not omit the section.

### Related

Link work items, design docs, related PRs, or relevant trace evidence when available.

### Release Notes Seed

One to three bullets that a product owner can reuse as a starting point for customer-facing release notes.

Include:
- user-visible capabilities, fixes, or behavior changes
- plain language focused on outcomes and value

Exclude:
- internal refactors, renames, test-only work, or infrastructure changes unless users would notice them

If nothing customer-visible changed, write exactly:
- `None: internal change only.`

Each bullet should stand on its own and avoid ticket IDs, module names, or implementation jargon.

## Principles

Use [Unslop](../unslop/SKILL.md) before showing the draft. Keep the required structure, validation details, and disclosure.

1. **What and Why over How** — Reviewers can read the diff for implementation details. Focus the description on intent and context that the code alone doesn't communicate.
2. **Stand-alone first line** — Someone scanning PR history should understand the change from the title alone.
3. **Proportional detail** — A one-file bug fix needs one-liner sections. A multi-phase migration needs grouped subsections. Match depth to scope.
4. **No filler** — Skip boilerplate phrases like "This PR does…" or "Changes include…". Start each section with the content directly.
5. **Write for reviewability** — Make the motivation, affected areas, validation, documentation impact, and risks explicit so a reviewer can assess the change efficiently.
6. **Release notes stay customer-facing** — The Release Notes Seed should describe externally visible outcomes in plain language, not implementation details or team-internal terminology.

## AI Disclosure Footer

- Always end the PR body with this exact footer block:

```md
---
Written with AI assistance.
```

- Keep the disclosure at the footer level of the PR body.
- Do not add the disclosure to the PR title.

## Output Format

Always return the PR content in two parts.

### PR Title

```text
<single-line ready-to-use PR title>
```

### PR Body

```md
This PR contains the following changes:

### What
...
### Why
...

### How
...

### Testing
...

### Documentation
...

### Breaking Changes / Risks
...

### Related
...

### Release Notes Seed
- ...

---
Written with AI assistance.
```

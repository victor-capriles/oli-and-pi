---
name: pr-review
description: "Use when reviewing pull requests, deciding if a PR is approvable, drafting review comments, classifying blocking issues versus nits, or checking code health, tests, design, and documentation in a proposed change. Use this even if the user only asks 'can I approve this PR?', 'review this PR', or 'draft review comments' without explicitly mentioning a review skill."
---

# Pull Request Review

Review pull requests with a code-review mindset first: identify bugs, risks, regressions, design problems, weak tests, and missing documentation before summarizing anything else.

Inspect changed code and tests against the relevant engineering and language guidance. Use the repository's own conventions for project-specific architecture and integration contracts.

This skill complements `pr-description`.

- Use `pr-review` to evaluate whether a pull request is approvable and to draft reviewer feedback.
- Use `pr-description` to draft or revise the author-side PR title/body content.
- Load both only when the user wants both review feedback and PR-description improvements.

Before performing a full review, read both reviewer references:

- [review-principles.md](./references/review-principles.md) for the approval standard.
- [what-to-look-for.md](./references/what-to-look-for.md) for the review checklist.

## Review Workflow

1. Gather review context.
Read the PR title, description, diff, surrounding code, prior discussion, and CI checks when available. Use the connected GitHub plugin for GitHub PRs. Review the local diff or supplied material when a remote read is unavailable, and identify any evidence you could not inspect.

2. Load reviewer references.
Read [review-principles.md](./references/review-principles.md) and [what-to-look-for.md](./references/what-to-look-for.md).

3. Load [Engineering principles](../engineering-principles/SKILL.md) before reviewing the diff. Load each language skill that applies to the code, tests, and closely related files, including mixed changes. Use [Go](../go/SKILL.md) for Go, [Python](../python/SKILL.md) for Python, [Rust](../rust/SKILL.md) for Rust, and [TypeScript](../typescript/SKILL.md) for TypeScript or TSX. Apply the project's own guidance too.
   When the diff affects an HTTP API contract, use [API design](../api-design/SKILL.md) to compare what existing callers send, receive, and can safely retry. Check behavior even when routes and schemas are unchanged.

4. Review the change itself.
Inspect the proposed change at two levels:
- code level: review each changed line in scope against the relevant language skill and repository standards
- change level: review correctness, design fit, complexity, behavior, regression risk, and surrounding context
- guard the bar: scan the diff for skipped tests, weakened assertions, suppression comments, relaxed tool configuration, swallowed errors, and faked implementations, as listed in [what-to-look-for.md](./references/what-to-look-for.md)

5. Classify findings.
Separate blocking issues from non-blocking nits. Do not blur preference-level feedback into blockers.

6. Decide the verdict.
Choose the lightest verdict that is technically justified.

7. Draft the review response. Use [Unslop](../unslop/SKILL.md) if drafting a PR review or line comments. Preserve the finding severity, supporting evidence, and required disclosure.
Produce the review in two stages:
- first, a reviewer-facing analysis for chat so the user can inspect the reasoning, gaps, and risk areas
- then, a GitHub-ready draft review that sounds like a human reviewer and can be posted with minimal editing
- always include the result of the language and architecture standards pass in the analysis, even when the result is `None`

## Classification Rules

Use `blocking` when the issue materially affects correctness, reliability, maintainability, required tests, required docs, or repository standards.

Use `nit` when the suggestion is polish, readability preference, or optional cleanup that should not block approval.

Prefix non-blocking polish comments with `Nit:`.

Good blocker examples:

- Missing or weak tests for a behavior change.
- Lowering the bar without a stated reason: skipped or deleted tests, weakened assertions, new suppression comments, or relaxed lint, type, or coverage settings.
- Logic that can return the wrong result or mishandle an edge case.
- Design choices that introduce avoidable coupling or complexity.
- Missing validation, error handling, or required documentation.
- Material violations of applicable language or architecture standards that harm correctness, maintainability, testability, or consistency with required repository patterns.

Good nit examples:

- Clearer naming suggestion.
- Small readability improvement.
- Comment wording or minor docstring cleanup.
- Optional simplification that does not affect correctness.

## Code-Level Review Requirements

Review Go, Python, Rust, and TypeScript changes against their respective skills before giving a verdict.

- Review changed source and tests line-by-line, not just the PR summary or the behavior delta.
- Check for meaningful issues in naming, typing, function shape, control flow, error handling, logging, docstrings, comments, tests, and repository conventions.
- Check the affected behavior against the project's documented architecture and integration contracts.
- Report only meaningful findings. Do not invent style-only feedback when the code is acceptable.
- Always populate `Code Standards Findings` in the review analysis.
- Write `None` in Code Standards Findings when the standards pass finds no issues.

## Verdict Criteria

### `Approve`

Use when the PR clearly improves or preserves code health and there are no blocking issues.

### `Approve with comments`

Use when there are no blocking issues, but there are non-blocking nits, follow-ups, or optional suggestions worth noting.

### `Request changes`

Use when blocking issues exist in correctness, design, maintainability, tests, documentation, or repository standards.

### `Needs another reviewer`

Use when the PR requires expertise, ownership, or validation that you do not have enough context to provide. Typical examples include security, privacy, concurrency, accessibility, product intent, or a language or subsystem outside your loaded standards.

## Comment Style

- Be factual, concise, and specific.
- Prefer evidence over preference.
- Explain why something is risky or insufficient.
- Suggest a direction when it is obvious, but do not rewrite the code unless asked.
- Call out good practices when they are worth reinforcing.

For the chat-facing analysis section:

- Keep the structure explicit and easy to audit.
- It is acceptable to call out blockers, test gaps, scope limits, and assumptions directly.
- This section is a reviewer assessment, not hidden chain-of-thought.

For the GitHub-facing draft section:

- Write like a reviewer speaking to the author, not like an assistant reporting to a user.
- Do not use `High`, `Medium`, or `Low` labels in the drafted PR comments.
- Do not include scaffolding such as `Open Questions`, `Scope Notes`, `Brief Change Summary`, or `Current verdict` inside the drafted PR comments.
- Keep the overall review comment short, direct, and technically grounded.
- Make each drafted line comment address one concrete issue.
- Prefer natural reviewer phrasing such as `I think this path can...`, `Could we add...`, or `Can we make this explicit...` when that tone fits the evidence.
- Avoid sounding theatrical, overly formal, or overly exhaustive.

## AI Disclosure Footer

- Always end the overall review comment with this exact footer block:

```md
---
Written with AI assistance.
```

- Keep the disclosure at the footer level of the overall review comment.
- Always end every inline line comment with the same footer block.

## PR Description Relationship

If the PR description is missing key context needed to review the change, mention that in the review.

If the user asks to improve the author-side PR title/body itself, load `pr-description` and handle that as a separate authoring task.

## Output Format

Always return the review in two sections, in this order.

### Review Analysis

This section is for chat. It helps the user understand the review before anything is posted.

#### Verdict

`<Approve | Approve with comments | Request changes | Needs another reviewer>`

#### Blocking Findings

- `<finding or "None">`

#### Code Standards Findings

- `<language or architecture finding, or "None">`

This subsection is mandatory for Go, Python, Rust, and TypeScript pull requests. If the standards pass found no issues, write `None` explicitly.

#### Nits

- `<nit or "None">`

#### Positive Observations

- `<good practice or "None">`

#### Missing Tests Or Docs

- `<gap or "None">`

#### Open Questions Or Assumptions

- `<question, assumption, or "None">`

#### Scope Notes

- `<what was reviewed, what was not reviewed, and why>`

#### Brief Change Summary

- `<1-3 sentence summary of the change and where the main risk sits>`

### Review Draft

This section is for GitHub. It should read like a human reviewer wrote it.

#### Overall Review Comment

```md
<ready-to-post overall review comment>

---
Written with AI assistance.
```

#### Draft Line Comments

- `path: <relative/path> | line: <line number> | severity: <blocking|nit> | comment: <ready-to-post line comment written in a natural reviewer voice>`

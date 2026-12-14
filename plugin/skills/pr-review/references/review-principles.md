# Review Principles

This file is a concise reviewer rubric for pull request review.

Pair this file with `what-to-look-for.md`, which covers the actual review checklist.

## Primary Goal

Approve changes that improve or preserve code health.

- Do not block on perfection.
- Do not approve changes that clearly make the codebase less correct, less maintainable, less understandable, or less tested.

## Reviewer Posture

- Prefer technical facts and repository standards over taste.
- Keep the author moving when the change is good enough to merge.
- Separate required changes from polish.
- If you are not qualified to judge a critical area, say so and recommend another reviewer.

## Core Review Areas

- Design: Does the change fit the system cleanly?
- Functionality: Does it do the right thing, including important edge cases?
- Complexity: Is it harder than it needs to be?
- Tests: Do the tests cover the behavior change and fail for the right reasons?
- Naming and comments: Are names clear and comments useful?
- Documentation: Does the change require README, API, or operational docs updates?
- Consistency: Does the change follow repository or local standards?

## Depth Expectations

- Review every changed human-written or AI-generated line that is in scope.
- Read surrounding context when the diff alone is insufficient.
- Explicitly call out any files or concerns you did not review.

## Blocking Versus Nit

- Block when the issue affects correctness, safety, maintainability, required tests, required docs, or defined standards.
- Use `Nit:` for optional polish, personal preference, or minor readability improvements.

## Verdicts

- `Approve`: no blocking issues.
- `Approve with comments`: no blockers, but useful non-blocking feedback exists.
- `Request changes`: at least one blocker exists.
- `Needs another reviewer`: missing expertise, ownership, or context prevents a reliable approval decision.

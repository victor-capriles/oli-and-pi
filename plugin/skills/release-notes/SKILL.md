---
name: release-notes
description: "Draft or revise release notes from a project repository, version range, release tag, date window, or set of merged pull requests. Use when asked for a changelog, release summary, or customer-facing update."
---

# Release notes

## Establish the scope

Identify the repository or repositories and the exact release range. Use release tags, supplied revisions, a confirmed date window, or a list of merged pull requests. Follow the repository's versioning conventions. If the range is unclear, ask which releases to compare.

Use the connected GitHub plugin to read GitHub releases and pull requests. When it cannot supply a needed comparison, use available local Git history, supplied PR details, or an export. Report gaps in coverage.

## Choose what goes in

- Prefer a PR's Release Notes Seed when it has one. Skip seeds that explicitly mark the change as internal only.
- For a PR without a seed, read the title, body, and relevant commits. Include it when there is a concrete change users or maintainers of the public interface will notice.
- Group related changes by outcome. Keep rollouts, breaking changes, migrations, and known limitations clear when the source supports them.
- Use plain language and avoid naming internal services or implementation details that readers cannot act on.

## Draft and verify

Use [Unslop](../unslop/SKILL.md) to tighten the draft. Preserve any supported limits, upgrade steps, and rollout conditions.

Use only the sections the release needs. A small release can be one short list.

```markdown
# [Project] release notes · [Version or date]

## What's new
- [New capability and who can use it]

## Improvements and fixes
- [Observable improvement or fix]

## Upgrade notes
- [Required action, breaking change, or known limitation]
```

Check each claim against its source. Give the developer the relevant PR or commit links alongside the draft. If the developer requests publication, preview the exact text and destination and wait for approval before using a connected Codex plugin. If publication is unavailable, provide the draft and say where it was intended to go.

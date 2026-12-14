---
name: unslop
description: "Tighten project prose for its intended reader. Use when drafting or revising pull request descriptions, review comments, commit messages, release notes, or project documentation."
---

# Unslop

Keep the information the reader needs to understand the change, review it, or act on it. Use the project's template and the author's intended tone.

1. Lead with the change, finding, or action. Name the affected behavior and the relevant limit or trade-off. Use concrete evidence where the draft makes a claim.
2. Cut repeated summaries, generic praise, filler introductions, and headings that add no information. Use plain verbs and the terms the project already uses. Split sentences when ideas are hard to follow together.
3. Keep facts, uncertainty, technical terms, code, citations, release-note markers, and required disclosures intact. Preserve finding severity and the distinction between checks that ran and checks still pending. Edit before approval so the exact approved text can be used.
4. Read the result as its intended audience. Give reviewers the motivation, impact, and evidence. Give documentation readers the steps, expected result, and relevant conditions. Keep commit subjects and footers in the repository's required format.

For example, replace “Improves the reliability of the processing pipeline” with “Retrying a failed export now resumes from the last saved checkpoint” when the diff supports that behavior. If a claim cannot be made precise from the evidence, narrow it or name the uncertainty.

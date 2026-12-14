---
description: "Prepare a branch for review, commit, push, and open a PR after approval. Check CI and optionally close approved work items after merge."
argument-hint: "Work-item link, key, or design document path (optional)"
---

Ship the current feature branch. Ask before staging, committing, pushing, or creating a PR. Leave merges to the developer. Use a normal push to the feature branch only. Protect the base, default, and other branches the project designates as protected.

1. Resolve the base branch with `agentic-config`. Confirm the repository and remote. Use the connected GitHub plugin for GitHub PRs and CI status. If it cannot perform a requested operation, report what is unavailable and continue with any independent local work or drafts.
2. Check for an existing PR before opening another. If it is already merged, go to step 8. If `/review` has not run on this branch, offer it before shipping.
3. If the project requires a version or changelog update for this change, check whether the branch already includes one. Preview the intended bump and follow the project's versioning and release conventions after approval.
4. List the changed files and stage only the approved paths. Use `unslop` on the commit message before presenting it for approval. Follow the repository's commit conventions or use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) when it has none.
5. Preview the push target and push the approved feature branch to the confirmed remote.
6. If there is no PR, load `pr-description` and preview the title, body, base, and head. After approval, create the PR with the GitHub plugin when available and give the developer the link. Follow the repository's draft and CI conventions.
7. Check CI with the GitHub plugin when available. For pending checks, provide the link and resume when the developer asks to check again. For a failure, inspect the available diagnostics or ask for the failing excerpt. Use `tdd` for applicable code defects with a focused reproduction. Run the relevant local checks and follow the commit and push previews in steps 4 and 5. Stop after two unsuccessful fix attempts and report the failing check and evidence.
8. After confirming the merge, identify linked work items from the argument, PR, branch, commits, or design doc. If the developer wants closure, load `issue-tracking`, preview the exact items and transitions, then update the approved items through the connected tracker plugin. Leave this step out when the project has no related item.

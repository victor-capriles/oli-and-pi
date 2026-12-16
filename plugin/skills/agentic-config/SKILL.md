---
name: agentic-config
description: "Resolve a repository's base branch or manage the optional local config for projects that use the shared cross-repository workflow. The config records checkout paths and base branches."
---

# Agentic config

For projects that use the shared local workflow, keep `~/.config/agentic/config.yaml` in the same environment that runs the project commands. Keep it outside version control. Ports and secrets belong in each project's own settings.

```yaml
repos:
  <entry>:                 # last part of the repo's git remote URL
    path: <absolute path>  # repo root as seen by this runtime
    base_branch: <branch>  # the project's chosen integration branch
```

Both fields must be non-empty strings. The config reader rejects entries with missing, null, or empty values.

## Resolve the base branch

Use the related PR's base if there is already a PR. Otherwise use the project's documented or configured integration branch. If neither is set, use the remote's default branch from a local remote HEAD ref or repository metadata available through the GitHub plugin. Ask for the intended base when none is established. Use the existing refs, and report a missing base ref before trying to compare or branch from it.

Read this configuration only if it exists or the repository expects it. A repo with its own local workflow can use that workflow directly.

## Boundaries

- **Always:** Ask the developer for every value and show the file after writing it.
- **Ask first:** before replacing an existing entry.
- Use existing checkouts and refs. Keep tokens, passwords, and ports in the project's own settings.

## 1. Load

Check whether `~/.config/agentic/config.yaml` exists using the current shell.

```bash
cat ~/.config/agentic/config.yaml 2>/dev/null || echo "MISSING"
```

- Exists: show it and ask: add, change, or remove an entry?
- `MISSING`: start from `repos: {}`.

## 2. Ask, one repo at a time

Ask for the folder path and base branch.

## 3. Check the folder

```bash
git -C <path> rev-parse --show-toplevel
git -C <path> remote get-url origin
```

- Either fails: say "clone it first, then rerun this skill" and skip this repo.
- `path` = the `--show-toplevel` output.
- Entry name = last part of the remote URL without `.git`:
  `https://github.com/example/example-api.git` → `example-api`.
- Entry name already in the file with another path: ask which one to keep.

## 4. Check the project setup

When the task needs to run commands in the checkout, follow the project's setup instructions in
`AGENTS.md`, the README, or its local development guide. If a necessary environment detail is unclear,
ask the developer.

## 5. Check the base branch

```bash
git -C <path> rev-parse --verify --quiet origin/<branch> || echo "NOT FOUND"
```

`NOT FOUND`: warn that `origin/<branch>` doesn't exist or isn't fetched yet, list what exists,
and ask the developer to confirm or correct.

```bash
git -C <path> branch -r
```

## 6. Write and show

Use the current shell to create the config directory if needed.

```bash
mkdir -p ~/.config/agentic
```

Write the whole file, keeping every other entry unchanged. Read it back using the current shell and show the result.

Example result:

```yaml
repos:
  example-app:
    path: /home/user/projects/example-app
    base_branch: main
  example-api:
    path: /home/user/projects/example-api
    base_branch: main
```

## Next

Point the developer to each repo's documented readiness check when it provides one.

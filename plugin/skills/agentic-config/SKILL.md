---
name: agentic-config
description: "Resolve a repository's base branch or manage the optional local config for projects that use the shared cross-repository workflow. The config records checkout paths, Conda environments, and base branches."
---

# Agentic config

For projects that use the shared local workflow, keep `~/.config/agentic/config.yaml` in the same environment that runs the project commands. Keep it outside version control. Ports and secrets belong in each project's own settings.

```yaml
repos:
  <entry>:                 # last part of the repo's git remote URL
    path: <absolute path>  # repo root as seen by this runtime
    conda_env: <env>       # base when the repo needs no env of its own
    base_branch: <branch>  # the project's chosen integration branch
```

Every field must be a non-empty string: the repos' config readers reject the whole file when
any entry has `null`, an empty value, or a missing or commented-out field. For a repo with no
Python dependencies to install (a Go repo, or one that only runs standard-library scripts),
use `conda_env: base`.

## Resolve the base branch

Use the related PR's base if there is already a PR. Otherwise use the project's documented or configured integration branch. If neither is set, use the remote's default branch from a local remote HEAD ref or repository metadata available through the GitHub plugin. Ask for the intended base when none is established. Use the existing refs, and report a missing base ref before trying to compare or branch from it.

Read this configuration only if it exists or the repository expects it. A repo with its own local workflow can use that workflow directly.

## Boundaries

- **Always:** ask the developer for every value; show the file after writing it.
- **Ask first:** creating a conda env; replacing an existing entry.
- **Never:** clone a repo; fetch, pull, or switch branches; run `poetry lock`; write tokens,
  passwords, or ports into the file.

## 1. Load

```bash
mkdir -p ~/.config/agentic && cat ~/.config/agentic/config.yaml 2>/dev/null || echo "MISSING"
```

- Exists: show it and ask: add, change, or remove an entry?
- `MISSING`: start from `repos: {}`.

## 2. Ask, one repo at a time

Ask for: folder path, conda env name (or `base` if the repo needs none), base branch.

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

## 4. Check the conda env

```bash
conda env list | awk '{print $1}' | grep -qx '<env>' && echo EXISTS || echo MISSING
```

Skip this check for `base`.

`MISSING`: tell the developer, ask for the name of the new env, confirm, then run:

```bash
conda create -n <env> python=<project-python-version>
conda activate <env> && pip install poetry
cd <path> && conda activate <env> && poetry install
```

- When the repo's `README.md` or `AGENTS.md` gives its own install command, use it instead of
  plain `poetry install`, e.g. `poetry install --with checks,dev,commits`.
- `poetry install` says the lock file is out of date: stop and ask.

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

Write the whole file, keeping every other entry unchanged, then:

```bash
cat ~/.config/agentic/config.yaml
```

Example result:

```yaml
repos:
  example-app:
    path: /home/user/projects/example-app
    conda_env: example-app
    base_branch: main
  example-api:
    path: /home/user/projects/example-api
    conda_env: example-api
    base_branch: main
```

## Next

Point the developer to each repo's checks:

```bash
cd <path> && conda activate <env> && poetry run inv doctor
```

# Python and Invoke workflow

## Goal

Create one predictable local workflow for installing dependencies, formatting code, linting, type checking, running tests, and enforcing the same baseline at commit time.

The important outcome is not "the repo has tools installed." The outcome is that a developer can open the repository, read one short section of the README, and know exactly which commands to run.

## When To Use This Skill

Use this recipe when a Python repository uses Invoke or needs a task runner. Keep its existing dependency manager and environment setup. Install Invoke and the selected development tools through that workflow.

For a new Python repo without an environment setup, recommend uv. Declare the supported Python
version and development dependencies in `pyproject.toml`, commit `uv.lock`, and keep the virtual
environment local to the checkout. For a small standalone script, `venv` and pip are a simple option.

Document setup separately from everyday checks. For a checkout with a committed uv lockfile, use
`uv sync --locked` to prepare the environment. Run tasks in that prepared environment.

```bash
uv run --no-sync inv check-quality
```

Use `inv` directly after activating a virtual environment, or `poetry run inv` in a Poetry project.

## Start With Repo Reality

Before changing files, inspect the repository and decide what you are standardizing around.

Check:

- whether the repo already uses Poetry, pip, uv, Hatch, Conda, or another environment manager
- whether the package layout is `src/`, flat package, or script-based
- whether tests are synchronous, asynchronous, or mixed
- how the repo runs commands in its project environment
- whether CI already runs linting, type checks, or tests
- whether strict docstring rules are realistic right now or would just create churn

Pick one environment policy and keep it consistent across `tasks.py`, the README, and any contributor guidance.

## Required Deliverables

Leave the repository with these pieces in place:

1. The project's dependency configuration declares the development tools it uses.
2. `tasks.py` exposes stable command names.
3. `invoke.yaml` makes task execution predictable.
4. `.pre-commit-config.yaml` enforces the same baseline before commit.
5. `README.md` documents installation and the everyday workflow.
6. For repos that run a server: `inv doctor`, `inv up`, `inv down` (and `inv trace` when the repo traces to Langfuse), a `/health_check` endpoint, and `AGENTS.md`.

If the repository already has equivalents, improve them instead of duplicating them.

## 1. Configure dependencies and tools

Declare development dependencies in the project's dependency configuration. Use `pyproject.toml` for tool settings when the project keeps them there.

Recommended developer tools:

- `ruff` for formatting and linting
- `mypy` for type checking
- `pytest` for tests
- `pytest-asyncio` only if the repo has async tests
- `invoke` for stable local commands
- `pre-commit` for commit-time enforcement

For a project that uses Poetry, these example groups show one way to organize the tools.

```toml
[tool.poetry.group.checks.dependencies]
mypy = "^1.10.1"
pytest = "^8.2.2"
ruff = "^0.5.0"

[tool.poetry.group.dev.dependencies]
invoke = "^2.2.0"

[tool.poetry.group.commits.dependencies]
pre-commit = "^3.7.1"
```

Add `pytest-asyncio` only when the test suite actually needs it.

Add tool configuration that matches the repository layout rather than copying defaults blindly:

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.mypy]
python_version = "3.12"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
check_untyped_defs = true

[tool.ruff]
fix = true
indent-width = 4
line-length = 120
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "W", "I"]
```

Adjust these decisions per repo:

- whether tests should be type-checked
- which directories MyPy and Ruff should exclude
- whether imports require a `src/` path adjustment
- how strict linting should be on day one
- whether docstring rules are part of the initial rollout or a later cleanup step

Prefer a baseline the repository can realistically pass after a focused cleanup pass. Do not introduce a rule set so strict that the team immediately learns to ignore it.

If you mark Poetry groups as optional, document the exact install command the repo now expects:

```bash
poetry install --with checks,dev,commits
```

When the project uses a lockfile, generate it in the target repo with its existing dependency manager.

## 2. Add Stable Invoke Tasks In `tasks.py`

The point of `tasks.py` is to give every repository the same command surface even when the internal paths differ.

Required commands:

- `inv format`
- `inv lint`
- `inv check-quality`
- `inv test`

Useful optional commands:

- `inv check-format`
- `inv clean`
- `inv list-python-files`

Default behavior:

- `format` mutates files with Ruff formatting
- `lint` runs Ruff checks and MyPy
- `check-quality` checks formatting, runs lint and type checks, then runs the default tests. Stop at the first failure without rewriting source files.
- `test` runs pytest
- `clean` removes caches and local build artifacts

These tasks call tools in the environment where Invoke is running.

```python
from invoke import task
from invoke.context import Context

QUALITY_PATHS = "./src ./tests ./main.py"


@task
def format(c: Context) -> None:
    c.run(f"ruff format {QUALITY_PATHS}")


@task
def lint(c: Context) -> None:
    c.run(f"ruff check {QUALITY_PATHS}")
    c.run("mypy ./src ./main.py --config-file pyproject.toml --show-error-codes")


@task
def test(c: Context) -> None:
    c.run("pytest tests")


@task(name="check-quality")
def check_quality(c: Context) -> None:
    c.run(f"ruff format --check {QUALITY_PATHS}")
    lint(c)
    test(c)
```

Document how to start Invoke in the project environment so each task finds the same tools developers use directly.

Adjust commands for the repo shape:

- add `pytest-asyncio` support only when needed
- widen or narrow target paths to match the actual package layout
- add `./agentic_workflow` to the Ruff and MyPy paths when the repo has the local run (see [local run](./local-run.md))
- set `PYTHONPATH=.` in the test command only when the layout requires it
- keep helper tasks small and obvious rather than building a task framework

## 3. Add `invoke.yaml`

Keep Invoke behavior explicit and easy to read:

```yaml
run:
  echo: true
project:
  name: Example Project
  repository: example-project
```

`run.echo: true` matters because it makes local task execution transparent. Developers should be able to see the exact commands behind `inv check-quality` or `inv test` without guessing.

## 4. Add `.pre-commit-config.yaml`

Commit-time hooks prevent easy-to-avoid drift.

Example baseline for a Python repo that uses pre-commit with Ruff.

```yaml
default_language_version:
  python: python3.12
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: check-added-large-files
      - id: check-case-conflict
      - id: check-merge-conflict
      - id: check-toml
      - id: check-yaml
      - id: debug-statements
      - id: end-of-file-fixer
      - id: mixed-line-ending
      - id: trailing-whitespace
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.5.0
    hooks:
      - id: ruff
      - id: ruff-format
```

Add more hooks only when they reflect the repo's actual workflow. Pre-commit should reinforce the normal path, not become a second independent toolchain.

## 5. Document The Workflow In `README.md`

If the workflow is not documented, it is not standard.

The README should show:

- how to activate or prepare the expected environment
- how to install dependencies
- how to start the application or service if relevant
- how to run `inv check-quality`
- how to run `inv test`
- what contributors should run before opening a PR

Example README structure for a Poetry project.

````md
## Local Development

```bash
poetry install --with checks,dev,commits
poetry run python main.py
```

## Developer Workflow

```bash
poetry run inv format
poetry run inv check-quality
poetry run pre-commit run --all-files
```
````

Use the same environment and invocation style in the README, contributor guidance, and CI.

## 6. Add The Local Run For AI Agents

When a project needs a local server workflow, document the commands that let a developer or agent check readiness, start it, and stop it:

- `inv doctor`: one PASS/WARN/FAIL line per check (project environment, configured tracing, agentic config, Git, and service dependencies), each problem with a next step; exit 1 on any FAIL
- `inv up`: start this repo's server in the background on its caller's port and wait until `/health_check` passes; fail first if a required dependency is down or the port is busy
- `inv down`: stop what `inv up` started
- `inv trace --session <id>` or `inv trace --trace <id>`: map and export Langfuse observations

Send test requests through the project's real entry point. For an integration change, exercise the calling application when it is available locally.

Do not write these from scratch. Copy the tested templates and follow the steps, rules and port lookup in [Local run for AI agents](./local-run.md). Skip this section for libraries and scripts.

## Rollout Sequence

Use this order when applying the workflow:

1. Update the project's dependency and tool configuration.
2. Add or refine `tasks.py`.
3. Add `invoke.yaml`.
4. Add `.pre-commit-config.yaml`.
5. Update `README.md`.
6. Install dependencies.
7. Run the formatter once.
8. Run `inv check-quality`.
9. Fix the issues surfaced by the stricter tooling.
10. For repos that run a server: add the local run and `AGENTS.md`.

The cleanup pass is part of the work. Tooling that immediately fails and stays broken does not improve developer experience.

## Validation Checklist

Validate the workflow end to end:

```bash
inv --list
inv check-quality
pre-commit run --all-files
```

For repos with the local run, also run `inv doctor`, then `inv up` twice and `inv down` (expect STARTED, ALREADY RUNNING, STOPPED).

Run the tasks through the project's documented environment, such as an active virtual environment, uv, or Poetry.

## Common Mistakes

- copying tool configuration from another repo without adjusting paths or strictness
- documenting different ways to select the environment without explaining which one the project uses
- enabling async tooling in a fully synchronous repo
- forgetting to account for `src/` layout imports during tests
- creating different task names in each repo and losing the shared `inv` workflow
- adding strict checks but not budgeting time to make the repo pass them
- letting `inv up` pick a free port instead of the port the caller uses

## Core Principle

Set up a workflow, not just a package list.

The repository should make these things obvious from day one:

- how developers install it
- which commands they run every day
- how quality checks are enforced
- how tests are executed
- how commit hooks match the same baseline

That consistency is the real developer experience.

# Make workflow

Use this recipe when a project needs a task runner and Make is the chosen runner.
Reuse existing targets and document which commands contributors and CI run.

## Quality and tests

Copy the [Makefile](./templates/Makefile) and the [quality script](./templates/agentic_workflow/quality.sh).
Set the commands in the Makefile to the project's own tools or checked-in scripts.
This example assumes the project already defines these pnpm scripts.

```makefile
FORMAT_COMMAND = pnpm run format
CHECK_FORMAT_COMMAND = pnpm run format:check
LINT_COMMAND = pnpm run lint
TYPECHECK_COMMAND = pnpm run typecheck
TEST_COMMAND = pnpm test
```

| Target | What it runs |
| --- | --- |
| `make format` | Apply formatting. This can change source files. |
| `make lint` | Run the project's read-only lint command. |
| `make check` | Check formatting, lint, run type checks when `TYPECHECK_COMMAND` is set, then run the default test suite. Stop at the first failure. |
| `make test` | Run the project's default test suite separately. |

Use an optional type-check command when the project has one. For a project without
a local service, keep the quality targets and set `.DEFAULT_GOAL := check`.

For a project that starts a local service, use the [local run recipe](./local-run.md).

## Verify

Run `make check` through the same setup contributors use. Confirm that
`make check` leaves source files untouched and returns a failure when a check fails.
From this recipe directory, run the [quality template tests](./templates/tests/test-quality.sh)
with GNU Make and Bash on your PATH.

```sh
bash templates/tests/test-quality.sh
```

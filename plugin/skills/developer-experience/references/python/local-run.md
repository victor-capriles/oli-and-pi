# Local Run For AI Agents

Use these tasks in Python service repos that use Invoke. Run them in the project environment, using an activated environment, `uv run --no-sync inv`, or `poetry run inv` as appropriate.

```bash
inv doctor      # report readiness and actionable failures
inv up          # start this service in the background and wait until healthy
inv down        # stop the process managed by inv up
inv trace --session <id>   # for projects that use Langfuse
```

Send the test request through the entry point affected by the change. Use the calling app for integration behavior and the documented direct endpoint for service behavior. For projects that trace, use the session ID returned by that request to inspect its trace.

## Contents

- [When it applies](#when-it-applies)
- [Files to add](#files-to-add)
- [Steps](#steps)
- [Rules](#rules)
- [Choosing the port](#choosing-the-port)
- [AGENTS.md sections](#agentsmd-sections)
- [Validation](#validation)

## When It Applies

Use the local run for projects that need a server process, such as a web application, service, or agent. Libraries and scripts can use their existing test and run commands.

## Files To Add

Copy from [templates](./templates/):

| Template | Goes to | What it does |
|---|---|---|
| [workflow.py](./templates/agentic_workflow/workflow.py) | `agentic_workflow/` | Checks and output format, plus starting, probing and stopping the server. Generic; do not edit. |
| [agentic_config.py](./templates/agentic_workflow/agentic_config.py) | `agentic_workflow/` | Reads `~/.config/agentic/config.yaml` and checks git state. Generic; do not edit. |
| [doctor.py](./templates/agentic_workflow/doctor.py) | `agentic_workflow/` | The repo's environment checks and service dependencies. Fill in the `TEMPLATE:` spots. |
| [trace_reader.py](./templates/agentic_workflow/trace_reader.py) | `agentic_workflow/` | `inv trace` logic. Only for repos that trace to Langfuse. |
| [__init__.py](./templates/agentic_workflow/__init__.py) | `agentic_workflow/` | Package marker. |
| [tasks_local_run.py](./templates/tasks_local_run.py) | merge into `tasks.py` | The `doctor`, `up`, `down` and `trace` tasks and the server spec. |
| [tests](./templates/tests/) | `tests/unit/` | Tests for all of the above. |

`agentic_workflow/` goes at the repo root, next to `tasks.py` and outside `src/`. It is local tooling, so it stays out of the Docker image and the wheel, and every repo has it at the same path. Keep the name `agentic_workflow`.

## Steps

1. **Copy** the files above. Add `agentic_workflow` to the paths the repo's ruff, mypy and coverage settings check, and set `pythonpath = ["."]` under `[tool.pytest.ini_options]` so the tests can import it.
2. **Fill in `doctor.py`:**
   - `THIS_REPO`: the repo's name in the agentic config (last part of its git remote URL).
   - `check_project_environment()`: add the project's read-only Python version or dependency checks if it has them. Return a `CheckResult` for each check. The default reports the current Python version and warns that dependency verification is unconfigured.
   - `DOTENV_OVERRIDE`: the `override` value of the app's own `load_dotenv` call. Use `False` when the app does not choose one.
   - `DEPENDENCIES`: add one entry for each service the repo calls. Mark it `required=False` when only specific features use it. If the service URL is stored in project configuration, use that configuration in `check_dependency`.
   - `load_app_secrets()`: use the app's loader when the project needs one for tracing. The default uses the project's environment.
   - `create_langfuse_client()`: use the app's client factory when it has one (proxy settings).
   - Langfuse credential checks run when the tracing environment is configured. Add any readiness checks that the project itself requires.
3. **Fill in `tasks.py`:** set `SERVER_NAME`, `SERVER_PORT` (see [Choosing the port](#choosing-the-port)), the server command, and how the port is forced (`extra_env` or a CLI argument). Use `TRACE_FILE_PREFIX = "<repo>-trace-"`. Keep the repo's typed `task` wrapper if it has one.
4. **Add `/health_check`** to the server. It must return HTTP 200 with `{"status": "ok"}`, without auth.
5. **Add `.local/` to `.gitignore`.** PID and log files go there.
6. **Declare direct dependencies** through the project's dependency manager. The Invoke tasks use `invoke`, the registry reader uses `pyyaml`, and the default environment loader uses `python-dotenv`. For projects that use Langfuse, include `langfuse>=5.3.0,<6`, `httpx`, the trace reader, and its tests.
7. **Langfuse session ID** (projects that trace): use the project's request or conversation identifier as the Langfuse session ID. Propagate it to participating services when the workflow spans more than one process. Use [telemetry](../../../telemetry/SKILL.md) for Langfuse instrumentation patterns.
8. **Remove every `TEMPLATE:` marker** once its spot is filled in: `grep -rn "TEMPLATE:"` must return nothing.
9. **Write the AGENTS.md sections** below.
10. **Agentic config entry:** ask the developer to load the `agentic-config` skill and add this repo. Never write the developer's config without asking.

For a Poetry project, the existing lockfile check is available as an opt-in. Import these helpers in `doctor.py` and use them in the project environment check.

```python
from .workflow import check_locked_dependencies, check_python_version, read_required_python


def check_project_environment(project_root: Path) -> list[CheckResult]:
    return [
        check_python_version(read_required_python(project_root / "pyproject.toml")),
        check_locked_dependencies(project_root),
    ]
```

## Rules

- **One test task name:** `inv test`. An existing alias such as `tests` can stay.
- **`.env`:** always `<repo root>/.env`, loaded with the app's `override`. Never edit `.env`; ask the developer.
- **Required dependencies:**
  - the agentic config must have an entry for each one (doctor FAILs without it, even when the service is running);
  - doctor WARNs when one is down, because unit tests run without it;
  - `inv up` FAILs before starting anything when one is down.
- **Optional dependencies:** always WARN, never FAIL. They need no config entry; the hint suggests adding one.
- **`inv up` starts only this repo.** Dependency hints use the registry to point to each checkout's documented startup instructions.
- **No secrets in output.** Checks report variable names and error types, never values. Langfuse debug logging stays off.
- **Do not install, fetch or switch branches.** Doctor reports wrong envs and git state; the developer fixes them.

## Read a Langfuse trace or session

Give exactly one selector.

```bash
inv trace --session <session-id>
inv trace --trace <trace-id>
```

The [Observations API v2](https://langfuse.com/docs/api-and-data-platform/features/public-api#v2)
is available on Langfuse Cloud and self-hosted Langfuse v4. The command polls for up
to 60 seconds over an observation window starting seven days ago and ending at
the polling deadline. Set `TRACE_FROM` and `TRACE_TO` to ISO 8601 timestamps with
time zones to change this window.

The command prints the step tree with ERROR and WARNING messages. The temporary
JSON file contains the returned observations grouped by trace ID, with trace and
session context where available. Langfuse applies its own metadata limits. The
command masks Langfuse keys in both outputs. Remove the JSON file after use.

## Choosing The Port

There is no port table. Every server runs on the port its **caller** already uses, so nothing needs reconfiguring:

| The repo is | Read the port from |
|---|---|
| A service with a local caller | The calling project's README, `.env.example`, or checked-in configuration defaults. |
| A standalone application | Its own documented local port or server configuration. Ask the developer if there is no established value. |

Put the port in `SERVER_PORT` and force it in `inv up` through the variable or argument the app reads. If the port is busy, `inv up` FAILs and says how to find the process. It never picks another port. If our own server already answers there, it prints `ALREADY RUNNING`. A port that disagrees with the caller shows up in the caller's doctor as `not running at <url>`.

## AGENTS.md Sections

Every repo with a local run documents it in `AGENTS.md` with these sections, in this order. Keep each one short and command-first:

1. **Setup.** Show how to prepare the project environment, install dependencies, and run Invoke in it.
2. **Run:** `inv doctor`, `inv up`, `inv down`, the port, where logs go (`.local/<name>.log`).
3. **Depends on:** each dependency, required or optional, and the repo that starts it.
4. **Environment:** which `.env` keys matter (names only) and how secrets load.
5. **Quality:** `inv check-quality` for all checks including tests, or `inv test` for tests alone.
6. **Secrets:** never print or edit `.env`, credentials or tokens; ask the developer.
7. **Send a test request:** give the actual command, endpoint, or application flow and the expected response. For an Invoke request task, define defaults for its options and reject a missing payload before sending a request.
8. **Read the trace:** for projects that trace, show `inv trace --session <session-id>` or the project's equivalent, explain the output, and remove temporary trace files after use.
9. **Off-limits:** files and actions the AI agent must not touch.

## Validation

```bash
inv check-quality
inv doctor
inv up
inv up
```

Use the project's documented invocation for each command. Stop and diagnose a failure before continuing. Expect `STARTED` on the first `up` and `ALREADY RUNNING` on the second.

Exercise the documented request while the service is running, either directly or through its caller. For projects with tracing, check that the resulting trace contains the affected steps. Then stop the service and verify that cleanup can be repeated.

```bash
inv down
inv down
```

Expect `STOPPED` on the first `down` and `NOT RUNNING` on the second. Verify that a required service being offline blocks startup.

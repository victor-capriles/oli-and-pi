# Local run with TypeScript

Use the [TypeScript workflow](./workflow.md) to prepare the Node.js and pnpm environment. For a library or script with no local server, use the quality and test scripts from that guide. Add the local run for projects that start a service.

## Set up the project

1. Copy the files in [agentic_workflow/](./templates/agentic_workflow/) to the same directory at the project root. Add the `doctor`, `up`, and `down` scripts and the `yaml` development dependency from [package.json](./templates/package.json) to the project's manifest.
2. Set the foreground command and its arguments in `local-run.ts`. The sample runs `src/server.ts` directly with Node, and `SERVICE_ENTRY` can select another entry point. Keep command arguments separate so paths with spaces work without shell quoting.
3. Use the port documented by the caller or standalone application. Configure that port in `local-run.ts` or with `SERVICE_PORT`. The sample passes it to the application as `PORT`. Adapt that setting if the application's startup command uses a different option. The workflow always uses the configured port.
4. Provide a loopback readiness endpoint that returns HTTP 200 without authentication when the service is ready. The default path is `/health_check`. Set `SERVICE_HEALTH_PATH` for an existing endpoint and `SERVICE_START_TIMEOUT` in seconds if startup needs a longer deadline.
5. Add `.local/` to `.gitignore`. Document the setup, service port, and a test request in the project's developer guide. Startup and application output go to `.local/typescript-workflow/service.log`. The same directory holds the private service ownership record.

## Configure doctor

Set `doctor.repoName` in `local-run.ts` to the last part of the repository's Git remote URL, without `.git`. `AGENTIC_REPO_NAME` can override the template's default. Add the checkout's `path` and `base_branch` to the `repos` mapping in `~/.config/agentic/config.yaml` following the [shared registry guide](../../../agentic-config/SKILL.md). An alternate registry can be selected with `AGENTIC_CONFIG_PATH`.

If the project has a read-only readiness command, set `doctor.environmentCheck` in `local-run.ts` with the executable and a separate list of arguments. For example, use `{ command: process.execPath, args: ["scripts/check-environment.mjs"] }` when the repository provides that script. Doctor reports the exit result. Run the command directly to see its diagnostics.

`pnpm doctor` checks the Node version, project readiness, service entry and settings, and registry. Git warnings report the current branch, dirty files, ahead and behind counts against the local `origin/<base_branch>` ref, and the last fetch age. The Git check uses local state. Fix `FAIL` results before proceeding. `WARN` results are advisory.

## Configure service dependencies

Set these variables in the project's development environment. Each list uses spaces between entries. Use a readiness endpoint that returns HTTP 200 without credentials or redirects.

| Variable | Entry format |
| --- | --- |
| `REQUIRED_DEPENDENCIES` | `repo=http://127.0.0.1:8000/health_check` |
| `OPTIONAL_DEPENDENCIES` | `repo=http://127.0.0.1:8001/health_check` |
| `REQUIRED_HEALTH_URLS` | `http://127.0.0.1:8002/health_check` |
| `OPTIONAL_HEALTH_URLS` | `http://127.0.0.1:8003/health_check` |

Use the named lists for dependencies with a known repository. `doctor` requires a registry entry for each named required dependency so it can point to the checkout's startup instructions. Optional dependencies and unnamed URLs can work without entries. An unavailable dependency warns in `doctor`. `up` checks the endpoints again before launching the application. An unavailable required dependency blocks startup, and an unavailable optional dependency warns. Start an offline dependency using the instructions in its own project.

## Read Langfuse observations

For a project that traces to Langfuse, also copy the `trace` script from [package.json](./templates/package.json). Supply `LANGFUSE_HOST`, `LANGFUSE_PUBLIC_KEY`, and `LANGFUSE_SECRET_KEY` through the project's environment. Doctor checks authentication when these settings are present. Give the trace command exactly one selector.

```sh
pnpm trace --session <session-id>
pnpm trace --trace <trace-id>
```

The command reads [Observations API v2](https://langfuse.com/docs/api-and-data-platform/features/public-api#v2) on Langfuse Cloud or self-hosted Langfuse v4. It polls for up to 60 seconds by default. The observation window starts seven days before the command runs and ends at the polling deadline. Set `TRACE_FROM` and `TRACE_TO` to ISO 8601 timestamps with time zones to read another window.

The command prints the observation tree with warning and error messages. It writes the returned observations grouped by trace ID to a unique temporary directory and redacts Langfuse keys from the summary and JSON. Langfuse applies its own metadata limits. Delete the export and its directory after inspecting them.

## Run and verify

Run `pnpm doctor` from the project root, then run `pnpm up` and expect `STARTED`. Send the documented test request, then run `pnpm up` again and expect `ALREADY RUNNING`. Run `pnpm down` and expect `STOPPED`. Run it again and expect `NOT RUNNING`.

If the configured port is occupied by a service started elsewhere, `pnpm up` reports the conflict and `pnpm down` reports `EXTERNAL SERVICE`. When startup fails, inspect the log path printed by `pnpm up`. If an owned process is still stopping, use the same `pnpm down` command to retry. An overlapping lifecycle command reports that the first command holds the lock. Retry after that command finishes.

## Process ownership

The recipe starts one supervisor per checkout. A loopback control endpoint authenticates ownership for that checkout. Shutdown uses that live supervisor to stop the service.

- On POSIX, the supervisor leads a separate process group and uses `ps` to verify it. Launch the service in the foreground and keep its subprocess workers in that group. Workers that start a new session need their own project lifecycle handling.
- On native Windows, the supervisor owns the directly launched Node process and its in-process workers. A project with child-process worker trees needs a project-specific way to own and stop those workers.

From a scratch copy of `templates/` with dependencies installed, run `pnpm run check` and `pnpm test`. The suite uses a real loopback service, a temporary Git checkout, and a local Langfuse API fixture. Its process-group worker cases run only on POSIX.

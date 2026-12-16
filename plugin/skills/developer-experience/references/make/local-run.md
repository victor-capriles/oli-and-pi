# Local run with Make

Use the local run for projects that start a service. Run it in the project's
documented development environment.

```sh
make doctor
make up
make down
make trace SESSION=<session-id>
make trace TRACE=<trace-id>
```

## Files to copy

Keep the Makefile at the project root and the scripts in `agentic_workflow/`.

| Template | Responsibility |
| --- | --- |
| [Makefile](./templates/Makefile) | Project settings and task names |
| [local-run.sh](./templates/agentic_workflow/local-run.sh) | Dispatches each local run task |
| [workflow.sh](./templates/agentic_workflow/workflow.sh) | Owns health probes, startup, PID records, logs, locks and shutdown |
| [doctor.sh](./templates/agentic_workflow/doctor.sh) | Checks setup, environment, dependencies and Langfuse credentials |
| [agentic-config.sh](./templates/agentic_workflow/agentic-config.sh) | Reads the shared repo registry and reports local Git state |
| [trace-reader.sh](./templates/agentic_workflow/trace-reader.sh) | Reads and summarizes Langfuse data when tracing is enabled |
| [Shell tests](./templates/tests/) | Exercises the templates using temporary projects |

Use GNU Make, Bash, curl, nohup, Git, and Mike Farah yq v4. The shell environment
must support Bash signals and process start information. Use jq with `make trace`.
Keep shell files LF with the [attributes rule](./.gitattributes) when sharing the
project across operating systems.

## Project setup

1. Set `SERVICE_PORT` to the port the service or its caller already uses. Set
   `SERVICE_HEALTH_PATH` to the readiness endpoint, which should return HTTP 200
   when healthy. Adjust `SERVICE_START_TIMEOUT` if startup needs a different deadline.
2. Provide `agentic_workflow/start-service.sh` using the project's foreground
   command. Pass `SERVICE_PORT` to the app and use `exec` for the process it starts.
   For example, `exec ./bin/server --port "$SERVICE_PORT"` runs a built Go server.
   Shutdown signals the group started by Make. Keep service workers in that group.
3. Set `ENVIRONMENT_CHECK_COMMAND` to the project's read-only readiness check.
   Doctor reports its exit status. If it fails, run the check directly to see
   its diagnostics. Use the project's usual settings. If it needs a loader,
   provide a trusted `agentic_workflow/environment.sh` that exports settings the
   way the app does.
4. Set `REPO_NAME` to the name used in `~/.config/agentic/config.yaml`. The registry
   uses a `repos` mapping with a checkout `path` and `base_branch` for each repo.
   Keep repo settings, health URLs and credentials in their respective projects.
   Doctor compares the current branch, dirty files, commits behind the local
   `origin/<base_branch>` ref, and age of `FETCH_HEAD`.
5. Add `.local/` to the project's ignore file. Document setup, the health URL,
   startup for dependencies, and a command or app flow for sending a test request.
   Startup logs go to `.local/make-workflow/service.log`.

List named health checks as space-separated `repo=health-url` entries. Use health
URLs that are reachable without credentials. For example:

```makefile
REPO_NAME = frontend
REQUIRED_DEPENDENCIES = example-api=http://127.0.0.1:8000/health_check
OPTIONAL_DEPENDENCIES = reports=http://127.0.0.1:8001/health_check
```

Doctor requires a registry entry for the current repo and each named required
dependency. An unavailable service is a warning in doctor. During `make up`,
an unavailable required service blocks startup and an optional service stays
a warning. When a named dependency is down, its registry path points to the
checkout that contains its startup instructions. Keep existing unlabelled health
URLs in `REQUIRED_HEALTH_URLS`, separated by spaces.

## Langfuse

Export `LANGFUSE_HOST`, `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` in the
project environment. Doctor checks authentication when these settings are
present. Use exactly one selector for a trace read.

The default `LANGFUSE_READ_API=observations` reads the [Observations API v2](https://langfuse.com/docs/api-and-data-platform/features/public-api#v2)
and exports the returned observation records grouped by trace ID. It requests
all documented field groups. Langfuse applies its own metadata limits. The
default observation window starts seven days ago and ends at the polling
deadline. Set `TRACE_FROM` and `TRACE_TO` to ISO 8601 timestamps for another window.

On an older self-hosted deployment with the [legacy Traces API](https://langfuse.com/faq/all/deprecated-api-migration#traces),
set `LANGFUSE_READ_API=traces`. This exports the full trace detail responses
including observations and any scores returned by that endpoint.

The reader polls for up to 60 seconds and prints a tree with ERROR and WARNING
messages. The exported JSON is in a unique temporary directory and Langfuse
key values are masked. Remove the JSON and its directory after inspecting them.

## Verify

- Run `make doctor` and review the results.
- Run `make up` twice. Expect `STARTED` and then `ALREADY RUNNING`. Send the
  documented test request while the service is running. For a traced project,
  read the request's trace or session ID with `make trace`.
- Run `make down` twice. Expect `STOPPED` and then `NOT RUNNING`. The task
  reports an external service on the configured port separately.
- With a required dependency offline, verify that doctor warns and startup fails.

From this recipe directory, run the fixture suites with Make, Git, yq and jq
on your PATH. They use local fixtures and require no Langfuse credentials or
running dependencies.

```sh
for test in templates/tests/test-*.sh; do
    bash "$test" || exit
done
```

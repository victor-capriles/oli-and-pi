"""Local run tasks to merge into the repo's tasks.py: doctor, up, down, and trace.

TEMPLATE: set the server constants, and keep the repo's own typed `task`
wrapper if it has one. Drop `show_trace` when the repo does not trace to Langfuse.
"""

import os
import sys
from pathlib import Path

from invoke import task
from invoke.context import Context
from invoke.exceptions import Exit

from agentic_workflow.doctor import load_dotenv_file, run_doctor_checks, run_up_checks
from agentic_workflow.workflow import (
    ServerSpec,
    ServerStartError,
    build_health_url,
    ensure_server_running,
    format_check_result,
    has_failures,
    stop_server,
)

PROJECT_ROOT = Path(__file__).resolve().parent
LOCAL_STATE_DIRECTORY = PROJECT_ROOT / ".local"
# TEMPLATE: the port in the project's local settings or the caller's configuration.
SERVER_NAME = "my-server"
SERVER_PORT = 8080
SERVER_STARTUP_TIMEOUT_SECONDS = 60.0
TRACE_FILE_PREFIX = "my-server-trace-"


def _server_spec() -> ServerSpec:
    """Describe this repo's server as a background process on the caller's port."""
    return ServerSpec(
        name=SERVER_NAME,
        # TEMPLATE: the command that serves the app in the foreground, run with this interpreter.
        command=(sys.executable, "-m", "my_package.server"),
        cwd=PROJECT_ROOT,
        health_url=build_health_url("127.0.0.1", SERVER_PORT),
        pid_file=LOCAL_STATE_DIRECTORY / f"{SERVER_NAME}.pid",
        log_file=LOCAL_STATE_DIRECTORY / f"{SERVER_NAME}.log",
        startup_timeout_seconds=SERVER_STARTUP_TIMEOUT_SECONDS,
        # TEMPLATE: force the port through the variable or CLI argument the app reads.
        extra_env={"PORT": str(SERVER_PORT)},
    )


@task
def doctor(c: Context) -> None:
    """Check the environment, local config, Git, and dependencies. Exit 1 on any FAIL.

    Args:
        c: Invoke execution context.
    """
    _ = c
    results = run_doctor_checks(PROJECT_ROOT)
    for result in results:
        print(format_check_result(result))
    if has_failures(results):
        raise Exit(code=1)


@task
def up(c: Context) -> None:
    """Start this repo's server in the background and wait until it is healthy.

    Fails without starting anything when a required dependency is down; it never starts other repos.

    Args:
        c: Invoke execution context.
    """
    _ = c
    results = run_up_checks(PROJECT_ROOT)
    for result in results:
        print(format_check_result(result))
    if has_failures(results):
        raise Exit(code=1)
    try:
        print(ensure_server_running(_server_spec()))
    except ServerStartError as e:
        raise Exit(f"FAIL {e}", code=1) from e


@task
def down(c: Context) -> None:
    """Stop the server that `inv up` started.

    Args:
        c: Invoke execution context.
    """
    _ = c
    print(stop_server(_server_spec()))


@task(
    name="trace",
    help={
        "session": "Langfuse session ID to read",
        "trace": "one Langfuse trace ID",
    },
)
def show_trace(c: Context, session: str = "", trace: str = "") -> None:
    """Print a Langfuse step map and export observations grouped by trace ID.

    Args:
        c: Invoke execution context.
        session: Langfuse session ID.
        trace: Langfuse trace ID.
    """
    _ = c
    if bool(session) == bool(trace):
        raise Exit("FAIL trace: give exactly one of --session or --trace", code=1)
    try:
        import agentic_workflow.trace_reader as trace_reader
    except ImportError as e:
        if e.name not in {"agentic_workflow.trace_reader", "langfuse", "langfuse.api", "httpx"}:
            raise
        raise Exit(
            "FAIL trace: configure the project's trace reader with Langfuse Python SDK 5.3 or later",
            code=1,
        ) from e
    load_dotenv_file(PROJECT_ROOT)
    try:
        traces = trace_reader.fetch_traces(trace_reader.create_langfuse_api(), session, trace)
    except trace_reader.TraceError as e:
        raise Exit(
            f"FAIL trace: {e}\n     -> run the project's doctor task and check that the request reached the server",
            code=1,
        ) from e
    except Exception as e:  # Langfuse SDK raises transport and API errors without a shared base type
        raise Exit(f"FAIL trace: {type(e).__name__}\n     -> run the project's doctor task", code=1) from e
    lines, flagged = trace_reader.render_map(traces, os.getenv("LANGFUSE_HOST", ""))
    path = trace_reader.write_temp_file(trace_reader.traces_to_json(traces), TRACE_FILE_PREFIX)
    print("\n".join(lines))
    if flagged:
        print(f"\n{flagged} step(s) with ERROR or WARNING: judge them against the task")
    print(f"\nobservation export: {path} (delete it when done)")

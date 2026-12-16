"""Fetch full Langfuse traces for ``inv trace`` and build a short map of them.

This module backs ``inv trace``. It reads every trace in a Langfuse session
(``--session``) or one trace (``--trace``) from this repo's Langfuse project.
The full traces, with every field Langfuse returns, go to a temporary JSON file
readable only by the current user; the printed map shows the step tree with
durations and every ERROR or WARNING step with its full status message.

It exists so an AI agent can check a local change end to end: the map shows
where to look, and the file holds everything Langfuse has. Traces arrive a few
seconds after a request, so reads repeat until the result stops changing or
``TRACE_WAIT_SECONDS`` pass. Langfuse keys are masked in both outputs; nothing
else is. The caller deletes the file after reading it.
"""

import json
import os
import re
import tempfile
import time
from collections import defaultdict
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from langfuse.api import NotFoundError, ObservationsView, TraceWithFullDetails

from .doctor import create_langfuse_client, load_app_secrets, missing_langfuse_vars

TRACE_WAIT_SECONDS = 60.0
POLL_SECONDS = 5.0
PAGE_LIMIT = 100
# Session lists and full traces can take over 5 s, the SDK's default per-request timeout.
REQUEST_OPTIONS = {"timeout_in_seconds": 60}
FLAGGED_LEVELS = ("ERROR", "WARNING")
INDENT = "  "
KEY_PATTERN = re.compile(r"\b(?:sk|pk)-lf-[A-Za-z0-9-]+")


class TraceError(RuntimeError):
    """Raised when Langfuse cannot be reached or no trace arrives in time."""


def create_langfuse_api() -> Any:
    """Load secrets like the app does and return the Langfuse REST API client.

    Raises:
        TraceError: If secrets cannot be loaded or the Langfuse keys are missing.
    """
    try:
        load_app_secrets()
    except Exception as e:  # secret loaders raise without a shared base type
        raise TraceError(f"secret loading failed: {type(e).__name__}") from e
    missing = missing_langfuse_vars()
    if missing:
        raise TraceError(f"missing {', '.join(missing)}")
    # Langfuse debug logging prints the public key.
    os.environ["LANGFUSE_DEBUG"] = "false"
    return create_langfuse_client().api


def read_traces(api: Any, session_id: str, trace_id: str) -> list[TraceWithFullDetails]:
    """Return the full traces for one trace ID, or for every trace in a session, oldest first."""
    if trace_id:
        trace_ids = [trace_id]
    else:
        trace_ids = []
        page = 1
        while True:
            result = api.trace.list(
                session_id=session_id,
                page=page,
                limit=PAGE_LIMIT,
                order_by="timestamp.asc",
                request_options=REQUEST_OPTIONS,
            )
            trace_ids.extend(trace.id for trace in result.data)
            if page >= (result.meta.total_pages or 1):
                break
            page += 1
    traces = []
    for current_id in trace_ids:
        try:
            traces.append(api.trace.get(current_id, request_options=REQUEST_OPTIONS))
        except NotFoundError:
            continue
    return traces


def fetch_traces(
    api: Any,
    session_id: str,
    trace_id: str,
    *,
    wait_seconds: float = TRACE_WAIT_SECONDS,
    poll_seconds: float = POLL_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> list[TraceWithFullDetails]:
    """Read traces until two reads in a row return the same traces and steps, or the wait ends.

    Raises:
        TraceError: If no trace arrives within ``wait_seconds``.
    """
    deadline = clock() + wait_seconds
    previous_size: tuple[int, int] | None = None
    while True:
        traces = read_traces(api, session_id, trace_id)
        size = (len(traces), sum(len(trace.observations) for trace in traces))
        if traces and size == previous_size:
            return traces
        if clock() >= deadline:
            if traces:
                return traces
            label = f"trace {trace_id}" if trace_id else f"session {session_id}"
            raise TraceError(f"no trace for {label} after {wait_seconds:.0f}s")
        previous_size = size
        sleep(poll_seconds)


def mask_keys(text: str) -> str:
    """Replace Langfuse public and secret keys with ``***``."""
    return KEY_PATTERN.sub("***", text)


def _json_default(value: object) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def traces_to_json(traces: Sequence[TraceWithFullDetails]) -> str:
    """Serialize every field of the traces to JSON, with Langfuse keys masked."""
    payload = [trace.dict() for trace in traces]
    return mask_keys(json.dumps(payload, indent=2, ensure_ascii=False, default=_json_default))


def write_temp_file(text: str, prefix: str) -> Path:
    """Write text to a new temporary file that only the current user can read."""
    descriptor, path = tempfile.mkstemp(prefix=prefix, suffix=".json")
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        file.write(text)
    return Path(path)


def _duration(observation: ObservationsView) -> str:
    if observation.end_time is None:
        return "no end"
    return f"{(observation.end_time - observation.start_time).total_seconds():.2f}s"


def render_map(traces: Sequence[TraceWithFullDetails], host: str) -> tuple[list[str], int]:
    """Return the map lines and the number of ERROR or WARNING steps.

    Args:
        traces: Full traces, oldest first.
        host: Langfuse base URL used to print a link to each trace; empty skips the link.
    """
    lines: list[str] = []
    flagged = 0

    def add_steps(children: dict[str | None, list[ObservationsView]], parent: str | None, depth: int) -> None:
        nonlocal flagged
        for observation in children[parent]:
            line = f"{INDENT * depth}{observation.type} {observation.name} {_duration(observation)}"
            if observation.model:
                line += f" model={observation.model}"
            if observation.level in FLAGGED_LEVELS:
                flagged += 1
                line += f" {observation.level.value}"
            lines.append(line)
            if observation.level in FLAGGED_LEVELS and observation.status_message:
                lines.extend(
                    f"{INDENT * (depth + 1)}status: {message_line}"
                    for message_line in observation.status_message.splitlines()
                )
            add_steps(children, observation.id, depth + 1)

    for trace in traces:
        latency = f"{trace.latency:.2f}s" if trace.latency is not None else "no latency"
        lines.append(
            f"trace {trace.name} id={trace.id} env={trace.environment} {latency} {trace.timestamp.isoformat()}"
        )
        if host and trace.html_path:
            lines.append(f"{INDENT}url: {host.rstrip('/')}{trace.html_path}")
        observation_ids = {observation.id for observation in trace.observations}
        children: dict[str | None, list[ObservationsView]] = defaultdict(list)
        for observation in sorted(trace.observations, key=lambda item: item.start_time):
            parent = observation.parent_observation_id
            children[parent if parent in observation_ids else None].append(observation)
        add_steps(children, None, 1)
    return [mask_keys(line) for line in lines], flagged

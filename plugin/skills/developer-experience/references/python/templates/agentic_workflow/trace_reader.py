"""Read Langfuse observations for ``inv trace`` and group them by trace ID.

The reader polls Observations API v2 for a session or trace, builds a map of
its steps, and exports the returned observation records for detailed inspection.
The map and export mask Langfuse keys. The caller deletes the temporary export
after reading it.
"""

import json
import os
import re
import tempfile
import time
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import quote

from httpx import TimeoutException
from langfuse.api import LangfuseAPI, ObservationV2
from langfuse.api.core.api_error import ApiError

from agentic_workflow.doctor import create_langfuse_client, load_app_secrets, missing_langfuse_vars

TRACE_WAIT_SECONDS = 60.0
POLL_SECONDS = 5.0
LOOKBACK_DAYS = 7
PAGE_LIMIT = 100
OBSERVATION_FIELDS = "core,basic,time,io,metadata,model,usage,prompt,metrics,trace_context"
FLAGGED_LEVELS = ("ERROR", "WARNING")
INDENT = "  "
KEY_PATTERN = r"\b(?:sk|pk)-lf-[A-Za-z0-9-]+"


class TraceError(RuntimeError):
    """Raised when Langfuse cannot return usable observations."""


@dataclass(frozen=True)
class Trace:
    """Observations and the trace context returned with them, oldest observation first."""

    id: str
    name: str | None
    timestamp: datetime
    environment: str | None
    project_id: str
    session_id: str | None
    observations: tuple[ObservationV2, ...]


def create_langfuse_api() -> LangfuseAPI:
    """Load the app's secrets and return its Langfuse REST API client."""
    try:
        load_app_secrets()
    except Exception as e:  # Secret loaders raise without a shared base type.
        raise TraceError(f"secret loading failed: {type(e).__name__}") from e
    missing = missing_langfuse_vars()
    if missing:
        raise TraceError(f"missing {', '.join(missing)}")
    # Langfuse debug logging prints the public key.
    os.environ["LANGFUSE_DEBUG"] = "false"
    return create_langfuse_client().api


def _window_bound(variable: str, default: datetime) -> datetime:
    """Read an optional time-zone-aware ISO 8601 bound without echoing its value."""
    value = os.getenv(variable)
    if not value:
        return default
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        timestamp = datetime.fromisoformat(value)
    except ValueError as e:
        raise TraceError(f"set {variable} to an ISO 8601 timestamp with a time zone") from e
    if timestamp.tzinfo is None:
        raise TraceError(f"set {variable} to an ISO 8601 timestamp with a time zone")
    return timestamp


def _group_traces(
    groups: dict[str, dict[str, ObservationV2]],
    session_id: str,
) -> list[Trace]:
    """Collect trace context and order traces and observations by their start time."""
    traces = []
    for trace_id, group in groups.items():
        observations = tuple(sorted(group.values(), key=lambda item: (item.start_time, item.id)))
        first = observations[0]
        traces.append(
            Trace(
                id=trace_id,
                name=next((item.trace_name for item in observations if item.trace_name), None),
                timestamp=first.start_time,
                environment=first.environment,
                project_id=first.project_id,
                session_id=next((item.session_id for item in observations if item.session_id), session_id or None),
                observations=observations,
            )
        )
    return sorted(traces, key=lambda trace: (trace.timestamp, trace.id))


def read_traces(
    api: LangfuseAPI,
    session_id: str,
    trace_id: str,
    *,
    from_start_time: datetime,
    to_start_time: datetime,
    deadline: float,
    clock: Callable[[], float],
) -> list[Trace] | None:
    """Return one complete observation snapshot, or None if pagination runs out of time."""
    groups: dict[str, dict[str, ObservationV2]] = defaultdict(dict)
    cursor = None
    seen_cursors: set[str] = set()
    while True:
        remaining = int(deadline - clock())
        if remaining <= 0:
            return None
        try:
            page = api.observations.get_many(
                session_id=session_id or None,
                trace_id=trace_id or None,
                fields=OBSERVATION_FIELDS,
                from_start_time=from_start_time,
                to_start_time=to_start_time,
                limit=PAGE_LIMIT,
                cursor=cursor,
                request_options={"timeout_in_seconds": remaining, "max_retries": 0},
            )
        except ApiError as e:
            if e.status_code == 404:
                raise TraceError("Observations API v2 is unavailable. Check your Langfuse deployment") from e
            if e.status_code in (401, 403):
                raise TraceError("Langfuse credentials rejected or missing observation read access") from e
            raise TraceError(f"Observations API v2 read failed (HTTP {e.status_code})") from e

        for observation in page.data:
            current_id = observation.trace_id or trace_id
            if not current_id:
                raise TraceError("Langfuse returned an observation without a trace ID")
            groups[current_id][observation.id] = observation

        cursor = page.meta.cursor
        if not cursor:
            return _group_traces(groups, session_id)
        if cursor in seen_cursors:
            raise TraceError("Langfuse returned a repeated observation cursor")
        seen_cursors.add(cursor)


def fetch_traces(
    api: LangfuseAPI,
    session_id: str,
    trace_id: str,
    *,
    wait_seconds: float = TRACE_WAIT_SECONDS,
    poll_seconds: float = POLL_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> list[Trace]:
    """Poll until two complete snapshots match or the wait expires."""
    deadline = clock() + wait_seconds
    now = datetime.now(timezone.utc)
    from_start_time = _window_bound("TRACE_FROM", now - timedelta(days=LOOKBACK_DAYS))
    to_start_time = _window_bound("TRACE_TO", now + timedelta(seconds=wait_seconds))
    if from_start_time >= to_start_time:
        raise TraceError("TRACE_FROM must be earlier than TRACE_TO")

    previous: list[Trace] | None = None
    latest: list[Trace] = []
    while True:
        try:
            traces = read_traces(
                api,
                session_id,
                trace_id,
                from_start_time=from_start_time,
                to_start_time=to_start_time,
                deadline=deadline,
                clock=clock,
            )
        except TimeoutException as e:
            if latest:
                return latest
            raise TraceError("Observations API v2 request timed out") from e
        if traces:
            latest = traces
            if traces == previous:
                return traces
        remaining = deadline - clock()
        if traces is None or remaining <= 0:
            break
        previous = traces
        sleep(min(poll_seconds, remaining))

    if latest:
        return latest
    label = f"trace {trace_id}" if trace_id else f"session {session_id}"
    raise TraceError(mask_keys(f"no trace for {label} after {wait_seconds:.0f}s"))


def _credential_pattern() -> re.Pattern[str]:
    """Match configured keys and standard Langfuse key strings."""
    keys = set()
    for variable in ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY"):
        if key := os.getenv(variable):
            keys.add(key)
            keys.add(json.dumps(key, ensure_ascii=False)[1:-1])
            keys.add(json.dumps(key, ensure_ascii=True)[1:-1])
    alternatives = [re.escape(key) for key in sorted(keys, key=len, reverse=True)]
    return re.compile("|".join([*alternatives, KEY_PATTERN]))


def mask_keys(text: str) -> str:
    """Mask Langfuse keys before printing text."""
    return _credential_pattern().sub("***", text)


def _redact(value: Any, keys: re.Pattern[str]) -> Any:
    """Mask keys in JSON names and values while preserving the types of other fields."""
    if isinstance(value, str):
        return keys.sub("***", value)
    if isinstance(value, dict):
        return {keys.sub("***", name): _redact(item, keys) for name, item in value.items()}
    if isinstance(value, list):
        return [_redact(item, keys) for item in value]
    return value


def traces_to_json(traces: Sequence[Trace]) -> str:
    """Export returned observation fields and available trace context with Langfuse keys masked."""
    keys = _credential_pattern()
    payload = [
        {
            "id": trace.id,
            "name": trace.name,
            "timestamp": trace.timestamp.isoformat(),
            "environment": trace.environment,
            "projectId": trace.project_id,
            "sessionId": trace.session_id,
            "observations": [json.loads(observation.json()) for observation in trace.observations],
        }
        for trace in traces
    ]
    return json.dumps(_redact(payload, keys), indent=2, ensure_ascii=False)


def write_temp_file(text: str, prefix: str) -> Path:
    """Write a unique temporary file with owner-only permissions on POSIX."""
    descriptor, path = tempfile.mkstemp(prefix=prefix, suffix=".json")
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        file.write(text)
    return Path(path)


def _duration(observation: ObservationV2) -> str:
    """Format the duration of a completed step."""
    if observation.end_time is None:
        return "no end"
    return f"{(observation.end_time - observation.start_time).total_seconds():.2f}s"


def render_map(traces: Sequence[Trace], host: str) -> tuple[list[str], int]:
    """Return the nested step map and the number of ERROR or WARNING steps."""
    lines: list[str] = []
    flagged = 0

    def add_steps(children: dict[str | None, list[ObservationV2]], parent: str | None, depth: int) -> None:
        nonlocal flagged
        for observation in children[parent]:
            name = observation.name or "(unnamed)"
            line = f"{INDENT * depth}{observation.type} {name} {_duration(observation)}"
            if observation.model:
                line += f" model={observation.model}"
            if observation.level in FLAGGED_LEVELS:
                flagged += 1
                line += f" {observation.level}"
            lines.append(line)
            if observation.level in FLAGGED_LEVELS and observation.status_message:
                lines.extend(
                    f"{INDENT * (depth + 1)}status: {message_line}"
                    for message_line in observation.status_message.splitlines()
                )
            add_steps(children, observation.id, depth + 1)

    for trace in traces:
        name = trace.name or "(unnamed)"
        environment = trace.environment or "default"
        lines.append(f"trace {name} id={trace.id} env={environment} {trace.timestamp.isoformat()}")
        if host:
            project_id = quote(trace.project_id, safe="")
            trace_id = quote(trace.id, safe="")
            lines.append(f"{INDENT}url: {host.rstrip('/')}/project/{project_id}/traces/{trace_id}")
        observation_ids = {observation.id for observation in trace.observations}
        children: dict[str | None, list[ObservationV2]] = defaultdict(list)
        for observation in trace.observations:
            parent = observation.parent_observation_id
            children[parent if parent in observation_ids else None].append(observation)
        add_steps(children, None, 1)
    keys = _credential_pattern()
    return [keys.sub("***", line) for line in lines], flagged

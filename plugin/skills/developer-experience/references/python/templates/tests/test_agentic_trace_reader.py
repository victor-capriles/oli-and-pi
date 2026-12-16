"""Unit tests for the Langfuse trace reader."""

import json
import os
import stat
from datetime import datetime, timedelta, timezone
from typing import Any
from unittest import mock

import httpx
import pytest
from langfuse.api import LangfuseAPI, ObservationV2
from langfuse.api.core.pydantic_utilities import parse_obj_as

from agentic_workflow import trace_reader

START = datetime(2026, 11, 3, 10, 0, tzinfo=timezone.utc)


def _observation(
    observation_id: str,
    name: str,
    *,
    trace_id: str = "t-1",
    parent: str | None = None,
    offset: float = 0.0,
    seconds: float = 1.0,
    level: str = "DEFAULT",
    status_message: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Build an observation as it arrives over the API."""
    start = START + timedelta(seconds=offset)
    return {
        "id": observation_id,
        "type": "SPAN" if model is None else "GENERATION",
        "name": name,
        "startTime": start.isoformat(),
        "endTime": (start + timedelta(seconds=seconds)).isoformat(),
        "projectId": "p",
        "traceId": trace_id,
        "traceName": "agent-request",
        "sessionId": "c-1",
        "parentObservationId": parent,
        "level": level,
        "statusMessage": status_message,
        "model": model,
        "input": '{"question": "late orders"}',
        "usageDetails": {"input": 1},
        "costDetails": {},
        "environment": "development",
    }


def _trace(trace_id: str, observations: list[dict[str, Any]]) -> trace_reader.Trace:
    """Build a trace with typed observations, in CLI presentation order."""
    rows = (parse_obj_as(ObservationV2, observation) for observation in observations)
    return trace_reader.Trace(
        id=trace_id,
        name="agent-request",
        timestamp=START,
        environment="development",
        project_id="p",
        session_id="c-1",
        observations=tuple(sorted(rows, key=lambda row: row.start_time)),
    )


class TestCreateLangfuseApi:
    """Tests for building the API client the way the app does."""

    def test_missing_keys_fail_by_name(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Secrets are loaded first and missing keys are reported by name only."""
        monkeypatch.setenv("LANGFUSE_HOST", "https://langfuse.example")
        monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
        monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
        with mock.patch.object(trace_reader, "load_app_secrets") as load_secrets:
            with pytest.raises(trace_reader.TraceError, match="missing LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY"):
                trace_reader.create_langfuse_api()

        load_secrets.assert_called_once_with()


class TestReadTraces:
    """Tests for reading one trace or every trace in a session."""

    @pytest.mark.parametrize(("session_id", "trace_id"), [("c-1", ""), ("", "t-1")])
    def test_reads_all_observation_pages(self, session_id: str, trace_id: str) -> None:
        """Both selectors use the real SDK and continue through an empty page with a cursor."""
        root = _observation("o-1", "root")
        child = _observation("o-2", "child", parent="o-1", offset=1)
        second = [_observation("o-3", "second", trace_id="t-2", offset=2)] if session_id else []
        pages = {
            None: {"data": [*second, child], "meta": {"cursor": "page-2"}},
            "page-2": {"data": [], "meta": {"cursor": "page-3"}},
            "page-3": {"data": [root], "meta": {"cursor": None}},
        }
        seen = []

        def send(request: httpx.Request) -> httpx.Response:
            assert request.url.path == "/api/public/v2/observations"
            params = request.url.params
            assert params.get("sessionId") == (session_id or None)
            assert params.get("traceId") == (trace_id or None)
            assert params["fromStartTime"].startswith("2026-11-03T10:00:00")
            assert params["toStartTime"].startswith("2026-11-04T10:00:00")
            assert params["limit"] == "100"
            assert {"io", "metadata", "model", "trace_context"} <= set(params["fields"].split(","))
            assert "parseIoAsJson" not in params
            assert request.extensions["timeout"]["read"] == 55
            cursor = params.get("cursor")
            seen.append(cursor)
            return httpx.Response(200, json=pages[cursor])

        with httpx.Client(transport=httpx.MockTransport(send)) as client:
            api = LangfuseAPI(base_url="https://langfuse.example", httpx_client=client)
            result = trace_reader.read_traces(
                api,
                session_id,
                trace_id,
                from_start_time=START,
                to_start_time=START + timedelta(days=1),
                deadline=60,
                clock=lambda: 5,
            )

        assert seen == [None, "page-2", "page-3"]
        assert result is not None
        assert [trace.id for trace in result] == (["t-1", "t-2"] if session_id else ["t-1"])
        assert [observation.id for observation in result[0].observations] == ["o-1", "o-2"]
        assert json.loads(trace_reader.traces_to_json(result))[0]["sessionId"] == "c-1"

    @pytest.mark.parametrize(
        ("status", "message"),
        [(401, "credentials rejected"), (403, "read access"), (404, "Observations API v2 is unavailable")],
    )
    def test_http_errors_have_actionable_messages(self, status: int, message: str) -> None:
        """Use the status without printing its body, which can include sensitive details."""
        transport = httpx.MockTransport(lambda _: httpx.Response(status, json={"error": "private body"}))
        with httpx.Client(transport=transport) as client:
            api = LangfuseAPI(base_url="https://langfuse.example", httpx_client=client)
            with pytest.raises(trace_reader.TraceError, match=message) as error:
                trace_reader.read_traces(
                    api,
                    "",
                    "t-9",
                    from_start_time=START,
                    to_start_time=START + timedelta(days=1),
                    deadline=60,
                    clock=lambda: 0,
                )

        assert "private body" not in str(error.value)

    def test_repeated_cursor_fails(self) -> None:
        """A stalled cursor is reported instead of submitting another identical request."""
        transport = httpx.MockTransport(lambda _: httpx.Response(200, json={"data": [], "meta": {"cursor": "same"}}))
        with httpx.Client(transport=transport) as client:
            api = LangfuseAPI(base_url="https://langfuse.example", httpx_client=client)
            with pytest.raises(trace_reader.TraceError, match="repeated observation cursor"):
                trace_reader.read_traces(
                    api,
                    "",
                    "t-9",
                    from_start_time=START,
                    to_start_time=START + timedelta(days=1),
                    deadline=60,
                    clock=lambda: 0,
                )


class TestFetchTraces:
    """Tests for waiting until complete observation snapshots stop changing."""

    def test_returns_after_two_matching_snapshots(self) -> None:
        """A payload update triggers another read even when the observation count stays the same."""
        row = _observation("o-1", "root")
        partial = _trace("t-1", [{**row, "endTime": None}])
        full = _trace("t-1", [row])
        sleep = mock.Mock()

        with mock.patch.object(trace_reader, "read_traces", side_effect=[[], [partial], [full], [full]]) as read:
            result = trace_reader.fetch_traces(mock.Mock(), "c-1", "", sleep=sleep, clock=lambda: 0.0)

        assert result == [full]
        assert sleep.call_count == 3
        assert read.call_args_list[0] == read.call_args_list[-1]

    def test_no_trace_after_the_wait_fails(self) -> None:
        """Nothing found before the deadline raises with the session in the message."""
        clock = iter([0.0, 58.0, 60.0])
        sleep = mock.Mock()
        with mock.patch.object(trace_reader, "read_traces", return_value=[]):
            with pytest.raises(trace_reader.TraceError, match="no trace for session c-1 after 60s"):
                trace_reader.fetch_traces(mock.Mock(), "c-1", "", sleep=sleep, clock=lambda: next(clock))

        sleep.assert_called_once_with(2.0)

    def test_returns_latest_complete_snapshot_when_the_wait_ends(self) -> None:
        """An unfinished page read at the deadline keeps the last complete result."""
        full = _trace("t-1", [_observation("o-1", "root")])
        clock = iter([0.0, 30.0, 60.0])
        with mock.patch.object(trace_reader, "read_traces", side_effect=[[full], None]):
            result = trace_reader.fetch_traces(mock.Mock(), "c-1", "", sleep=mock.Mock(), clock=lambda: next(clock))

        assert result == [full]

    def test_window_overrides_apply_to_every_poll(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """An explicit UTC window stays fixed while new observations arrive."""
        monkeypatch.setenv("TRACE_FROM", "2026-11-03T10:00:00Z")
        monkeypatch.setenv("TRACE_TO", "2026-11-04T10:00:00+00:00")
        full = _trace("t-1", [_observation("o-1", "root")])
        with mock.patch.object(trace_reader, "read_traces", return_value=[full]) as read:
            trace_reader.fetch_traces(mock.Mock(), "", "t-1", sleep=mock.Mock(), clock=lambda: 0.0)

        assert read.call_count == 2
        for call in read.call_args_list:
            assert call.kwargs["from_start_time"] == START
            assert call.kwargs["to_start_time"] == START + timedelta(days=1)


class TestOutput:
    """Tests for the map, the JSON file, and key masking."""

    def test_map_nests_steps_and_shows_full_error_messages(self) -> None:
        """Children are indented under parents and ERROR steps carry every line of their message."""
        trace = _trace(
            "t-1",
            [
                _observation(
                    "o-2", "inventory call", parent="o-1", offset=1, level="ERROR", status_message="timeout\nretry 2"
                ),
                _observation("o-1", "agent-request", seconds=3),
                _observation("o-3", "planner", parent="o-1", offset=0.5, model="gpt-4o"),
            ],
        )

        lines, flagged = trace_reader.render_map([trace], "https://langfuse.example/")

        assert lines == [
            "trace agent-request id=t-1 env=development 2026-11-03T10:00:00+00:00",
            "  url: https://langfuse.example/project/p/traces/t-1",
            "  SPAN agent-request 3.00s",
            "    GENERATION planner 1.00s model=gpt-4o",
            "    SPAN inventory call 1.00s ERROR",
            "      status: timeout",
            "      status: retry 2",
        ]
        assert flagged == 1

    def test_json_keeps_observation_fields_and_masks_keys(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Inputs stay in full and configured or standard Langfuse keys are masked in both outputs."""
        secret = 'custom-"secret"-key'
        monkeypatch.setenv("LANGFUSE_SECRET_KEY", secret)
        observation = _observation("o-1", "root", level="WARNING", status_message=f"sk-lf-1234-abcd and {secret}")
        observation["metadata"] = {secret: [secret]}
        observation["extraField"] = "preserved"
        trace = _trace("t-1", [observation])

        (record,) = json.loads(trace_reader.traces_to_json([trace]))
        lines, flagged = trace_reader.render_map([trace], "")

        assert (record["id"], record["projectId"], record["sessionId"]) == ("t-1", "p", "c-1")
        (row,) = record["observations"]
        assert row["input"] == '{"question": "late orders"}'
        assert row["usageDetails"] == {"input": 1}
        assert row["metadata"] == {"***": ["***"]}
        assert row["extraField"] == "preserved"
        assert row["statusMessage"] == "*** and ***"
        assert lines[-1].strip() == "status: *** and ***"
        assert flagged == 1

    def test_temp_file_is_private(self) -> None:
        """Verify the written content and the POSIX mode where supported."""
        path = trace_reader.write_temp_file("[]", "trace-test-")
        try:
            assert path.read_text(encoding="utf-8") == "[]"
            if os.name == "posix":
                assert stat.S_IMODE(path.stat().st_mode) == 0o600
        finally:
            path.unlink()

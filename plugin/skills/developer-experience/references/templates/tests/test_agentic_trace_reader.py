"""Unit tests for the Langfuse trace reader."""

import stat
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any
from unittest import mock

import pytest
from langfuse.api import NotFoundError, TraceWithFullDetails

from agentic_workflow import trace_reader

START = datetime(2026, 11, 3, 10, 0, tzinfo=timezone.utc)


def _observation(
    observation_id: str,
    name: str,
    *,
    parent: str | None = None,
    offset: float = 0.0,
    seconds: float = 1.0,
    level: str = "DEFAULT",
    status_message: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    start = START + timedelta(seconds=offset)
    return {
        "id": observation_id,
        "type": "SPAN" if model is None else "GENERATION",
        "name": name,
        "startTime": start,
        "endTime": start + timedelta(seconds=seconds),
        "parentObservationId": parent,
        "level": level,
        "statusMessage": status_message,
        "model": model,
        "input": {"question": "late orders"},
        "usage": {"input": 0, "output": 0, "total": 0},
        "usageDetails": {},
        "costDetails": {},
        "environment": "development",
    }


def _trace(trace_id: str, observations: list[dict[str, Any]]) -> TraceWithFullDetails:
    return TraceWithFullDetails.parse_obj(
        {
            "id": trace_id,
            "name": "agent-request",
            "timestamp": START,
            "sessionId": "c-1",
            "tags": [],
            "public": False,
            "environment": "development",
            "htmlPath": f"/project/p/traces/{trace_id}",
            "latency": 3.5,
            "observations": observations,
            "scores": [],
        }
    )


def _api(pages: list[list[str]], traces: dict[str, TraceWithFullDetails]) -> SimpleNamespace:
    def list_traces(**kwargs: Any) -> SimpleNamespace:
        page = kwargs["page"]
        data = [SimpleNamespace(id=trace_id) for trace_id in pages[page - 1]]
        return SimpleNamespace(data=data, meta=SimpleNamespace(total_pages=len(pages)))

    def get_trace(trace_id: str, **_: Any) -> TraceWithFullDetails:
        if trace_id not in traces:
            raise NotFoundError(body="not found")
        return traces[trace_id]

    return SimpleNamespace(
        trace=SimpleNamespace(list=mock.Mock(side_effect=list_traces), get=mock.Mock(side_effect=get_trace))
    )


class TestCreateLangfuseApi:
    """Tests for building the API client the way the app does."""

    def test_missing_keys_fail_by_name(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Secrets are loaded first; missing keys are reported by name only."""
        monkeypatch.setenv("LANGFUSE_HOST", "https://langfuse.example")
        monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
        monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
        with mock.patch.object(trace_reader, "load_app_secrets") as load_secrets:
            with pytest.raises(trace_reader.TraceError, match="missing LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY"):
                trace_reader.create_langfuse_api()

        load_secrets.assert_called_once_with()


class TestReadTraces:
    """Tests for reading one trace or every trace in a session."""

    def test_session_reads_every_page(self) -> None:
        """All pages are listed and each trace is fetched in full."""
        traces = {"t-1": _trace("t-1", []), "t-2": _trace("t-2", [])}
        api = _api([["t-1"], ["t-2"]], traces)

        result = trace_reader.read_traces(api, "c-1", "")

        assert [trace.id for trace in result] == ["t-1", "t-2"]
        assert api.trace.list.call_args.kwargs["session_id"] == "c-1"

    def test_requests_allow_slow_langfuse_responses(self) -> None:
        """Both calls override the SDK's 5 s default, which real session reads exceed."""
        api = _api([["t-1"]], {"t-1": _trace("t-1", [])})

        trace_reader.read_traces(api, "c-1", "")

        assert api.trace.list.call_args.kwargs["request_options"] == {"timeout_in_seconds": 60}
        assert api.trace.get.call_args.kwargs["request_options"] == {"timeout_in_seconds": 60}

    def test_missing_trace_id_returns_nothing(self) -> None:
        """A trace that Langfuse does not have yet is skipped, not an error."""
        assert trace_reader.read_traces(_api([], {}), "", "t-9") == []


class TestFetchTraces:
    """Tests for waiting until the traces stop changing."""

    def test_returns_once_two_reads_match(self) -> None:
        """A trace whose steps are still arriving is read again until it is stable."""
        partial = _trace("t-1", [_observation("o-1", "root")])
        full = _trace("t-1", [_observation("o-1", "root"), _observation("o-2", "child", parent="o-1")])
        reads = iter([[], [partial], [full], [full]])
        sleep = mock.Mock()

        with mock.patch.object(trace_reader, "read_traces", side_effect=lambda *_: next(reads)):
            result = trace_reader.fetch_traces(None, "c-1", "", sleep=sleep, clock=lambda: 0.0)

        assert result == [full]
        assert sleep.call_count == 3

    def test_no_trace_after_the_wait_fails(self) -> None:
        """Nothing found before the deadline raises with the session in the message."""
        clock = iter([0.0, 30.0, 61.0])

        with mock.patch.object(trace_reader, "read_traces", return_value=[]):
            with pytest.raises(trace_reader.TraceError, match="no trace for session c-1 after 60s"):
                trace_reader.fetch_traces(None, "c-1", "", sleep=mock.Mock(), clock=lambda: next(clock))

    def test_returns_what_arrived_when_the_wait_ends(self) -> None:
        """Traces still changing at the deadline are returned rather than lost."""
        reads = iter([[_trace("t-1", [])], [_trace("t-1", [_observation("o-1", "root")])]])
        clock = iter([0.0, 30.0, 61.0])

        with mock.patch.object(trace_reader, "read_traces", side_effect=lambda *_: next(reads)):
            result = trace_reader.fetch_traces(None, "c-1", "", sleep=mock.Mock(), clock=lambda: next(clock))

        assert [len(trace.observations) for trace in result] == [1]


class TestOutput:
    """Tests for the map, the JSON file, and key masking."""

    def test_map_nests_steps_and_shows_full_error_messages(self) -> None:
        """Children are indented under parents; ERROR steps carry every line of their message."""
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
            "trace agent-request id=t-1 env=development 3.50s 2026-11-03T10:00:00+00:00",
            "  url: https://langfuse.example/project/p/traces/t-1",
            "  SPAN agent-request 3.00s",
            "    GENERATION planner 1.00s model=gpt-4o",
            "    SPAN inventory call 1.00s ERROR",
            "      status: timeout",
            "      status: retry 2",
        ]
        assert flagged == 1

    def test_json_keeps_every_field_and_masks_keys(self) -> None:
        """Inputs stay in full; Langfuse keys anywhere in the payload are masked."""
        observation = _observation("o-1", "root", level="WARNING", status_message="bad key sk-lf-1234-abcd")

        text = trace_reader.traces_to_json([_trace("t-1", [observation])])

        assert '"question": "late orders"' in text
        assert "sk-lf-1234-abcd" not in text and "bad key ***" in text

    def test_temp_file_is_private(self) -> None:
        """The file is readable only by its owner."""
        path = trace_reader.write_temp_file("[]", "trace-test-")
        try:
            assert path.read_text(encoding="utf-8") == "[]"
            assert stat.S_IMODE(path.stat().st_mode) == 0o600
        finally:
            path.unlink()

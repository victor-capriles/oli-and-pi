"""Unit tests for the doctor, up, down, and trace Invoke tasks."""

import importlib.util
from pathlib import Path
from types import ModuleType
from unittest import mock

import pytest
from invoke.context import Context
from invoke.exceptions import Exit

from agentic_workflow.workflow import CheckResult, CheckStatus

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def tasks() -> ModuleType:
    """Load the repository's tasks.py, which is not on the test import path."""
    spec = importlib.util.spec_from_file_location("repo_tasks", PROJECT_ROOT / "tasks.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestDoctorUpDown:
    """Tests for the doctor, up, and down tasks."""

    def test_doctor_exits_nonzero_on_failure(self, tasks: ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
        """Any FAIL result prints the hint and exits with code 1."""
        results = [CheckResult("credentials", CheckStatus.FAIL, "expired", "refresh")]
        with mock.patch.object(tasks, "run_doctor_checks", return_value=results):
            with pytest.raises(Exit):
                tasks.doctor(Context())

        assert "FAIL credentials: expired\n     -> refresh" in capsys.readouterr().out

    def test_up_stops_before_starting_when_a_required_dependency_is_down(
        self, tasks: ModuleType, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """A failed dependency check exits before anything is launched."""
        down = [CheckResult("example-api", CheckStatus.FAIL, "not running", "start it")]
        with (
            mock.patch.object(tasks, "run_up_checks", return_value=down),
            mock.patch.object(tasks, "ensure_server_running") as start,
        ):
            with pytest.raises(Exit):
                tasks.up(Context())

        start.assert_not_called()
        assert "FAIL example-api: not running" in capsys.readouterr().out

    def test_up_starts_the_server_on_the_fixed_port(
        self, tasks: ModuleType, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """`inv up` starts only this repo's server, on the port the caller uses."""
        with (
            mock.patch.object(tasks, "run_up_checks", return_value=[]),
            mock.patch.object(tasks, "ensure_server_running", return_value="STARTED my-server") as start,
        ):
            tasks.up(Context())

        assert capsys.readouterr().out == "STARTED my-server\n"
        assert start.call_args.args[0].health_url == f"http://127.0.0.1:{tasks.SERVER_PORT}/health_check"

    def test_up_failure_exits_nonzero(self, tasks: ModuleType) -> None:
        """A failed start, such as a busy port, exits with a FAIL line."""
        with (
            mock.patch.object(tasks, "run_up_checks", return_value=[]),
            mock.patch.object(tasks, "ensure_server_running", side_effect=tasks.ServerStartError("port in use")),
        ):
            with pytest.raises(Exit, match="FAIL port in use"):
                tasks.up(Context())

    def test_down_stops_the_server(self, tasks: ModuleType) -> None:
        """`inv down` stops this repo's server."""
        with mock.patch.object(tasks, "stop_server", return_value="STOPPED my-server") as stop:
            tasks.down(Context())

        stop.assert_called_once()


class TestTraceTask:
    """Tests for the `inv trace` task."""

    def test_needs_exactly_one_id(self, tasks: ModuleType) -> None:
        """Neither or both IDs is a usage error."""
        with pytest.raises(Exit, match="exactly one of --session or --trace"):
            tasks.show_trace(Context())
        with pytest.raises(Exit, match="exactly one of --session or --trace"):
            tasks.show_trace(Context(), session="c-1", trace="t-1")

    def test_prints_map_and_file(self, tasks: ModuleType, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
        """The map, the flagged count, and the temporary file path are printed."""
        trace_reader = pytest.importorskip("agentic_workflow.trace_reader")
        with (
            mock.patch.object(tasks, "load_dotenv_file"),
            mock.patch.object(trace_reader, "create_langfuse_api"),
            mock.patch.object(trace_reader, "fetch_traces", return_value=[]),
            mock.patch.object(trace_reader, "render_map", return_value=(["trace t-1"], 1)),
            mock.patch.object(trace_reader, "traces_to_json", return_value="[]"),
            mock.patch.object(trace_reader, "write_temp_file", return_value=tmp_path / "trace-x.json") as write,
        ):
            tasks.show_trace(Context(), session="c-1")

        out = capsys.readouterr().out
        assert "trace t-1" in out
        assert "1 step(s) with ERROR or WARNING" in out
        assert f"observation export: {tmp_path / 'trace-x.json'} (delete it when done)" in out
        assert write.call_args.args[1] == tasks.TRACE_FILE_PREFIX

    def test_no_trace_exits_nonzero(self, tasks: ModuleType) -> None:
        """A missing trace fails with a hint to run doctor."""
        trace_reader = pytest.importorskip("agentic_workflow.trace_reader")
        with (
            mock.patch.object(tasks, "load_dotenv_file"),
            mock.patch.object(trace_reader, "create_langfuse_api"),
            mock.patch.object(
                trace_reader, "fetch_traces", side_effect=trace_reader.TraceError("no trace for session c-1 after 60s")
            ),
        ):
            with pytest.raises(Exit, match="FAIL trace: no trace for session c-1"):
                tasks.show_trace(Context(), session="c-1")

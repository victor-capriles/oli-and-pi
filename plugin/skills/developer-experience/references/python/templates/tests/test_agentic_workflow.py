"""Unit tests for the local environment checks and server lifecycle."""

import socket
import sys
from pathlib import Path

import pytest

from agentic_workflow import workflow as dev_workflow
from agentic_workflow.workflow import (
    CheckResult,
    CheckStatus,
    ServerSpec,
    ServerStartError,
    build_health_url,
    check_python_version,
    ensure_server_running,
    find_lock_mismatches,
    format_check_result,
    has_failures,
    health_url_for,
    is_healthy,
    is_process_alive,
    read_pid,
    read_required_python,
    stop_server,
)

HEALTH_SERVER_SCRIPT = """
import http.server, sys

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = b'{"status": "ok"}' if self.path == "/health_check" else b"{}"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass

print("fake server ready", flush=True)
http.server.HTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
"""


def _free_port() -> int:
    """Return a TCP port that is free on loopback right now."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _build_spec(tmp_path: Path, command: tuple[str, ...], port: int, timeout: float = 10.0) -> ServerSpec:
    """Build a server spec that keeps PID and log files inside the test directory."""
    return ServerSpec(
        name="fake",
        command=command,
        cwd=tmp_path,
        health_url=build_health_url("127.0.0.1", port),
        pid_file=tmp_path / ".local" / "fake.pid",
        log_file=tmp_path / ".local" / "fake.log",
        startup_timeout_seconds=timeout,
    )


class TestFormatCheckResult:
    """Tests for doctor output formatting."""

    def test_pass_result_omits_hint(self) -> None:
        """A passing check prints one line even when a hint is present."""
        result = CheckResult("python", CheckStatus.PASS, "3.12.7", "unused")

        assert format_check_result(result) == "PASS python: 3.12.7"

    def test_fail_result_includes_hint_line(self) -> None:
        """A failing check prints the hint on a second line."""
        result = CheckResult("python", CheckStatus.FAIL, "running 3.11.0", "activate the right env")

        assert format_check_result(result) == "FAIL python: running 3.11.0\n     -> activate the right env"

    def test_has_failures_ignores_warnings(self) -> None:
        """Warnings alone do not count as failures."""
        results = [CheckResult("a", CheckStatus.PASS, ""), CheckResult("b", CheckStatus.WARN, "")]

        assert has_failures(results) is False


class TestCheckPythonVersion:
    """Tests for the Python version check."""

    def test_matching_exact_pin_passes(self) -> None:
        """The running version equal to the pin passes."""
        assert check_python_version("3.12.7", current="3.12.7").status is CheckStatus.PASS

    def test_different_version_fails_with_hint(self) -> None:
        """A different running version fails with a hint to follow project setup."""
        result = check_python_version("3.12.7", current="3.11.9")

        assert result.status is CheckStatus.FAIL
        assert result.hint == "follow the project's documented environment setup"

    def test_range_constraint_is_not_enforced(self) -> None:
        """A range constraint passes because only exact pins are enforced."""
        assert check_python_version(">=3.12,<3.13", current="3.12.1").status is CheckStatus.PASS

    def test_reads_pin_from_pyproject(self, tmp_path: Path) -> None:
        """The Python pin is read from the Poetry dependency table."""
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text('[tool.poetry.dependencies]\npython = "3.12.7"\n')

        assert read_required_python(pyproject) == "3.12.7"


class TestFindLockMismatches:
    """Tests for the direct-dependency lock comparison."""

    def test_reports_only_mismatched_and_missing_packages(self, tmp_path: Path) -> None:
        """Matching packages are silent; different or missing ones are reported."""
        (tmp_path / "pyproject.toml").write_text(
            '[tool.poetry.dependencies]\npython = "3.12.7"\npydantic = "2.11.3"\nPython_Dotenv = "*"\nhttpx = "*"\n'
        )
        (tmp_path / "poetry.lock").write_text(
            '[[package]]\nname = "pydantic"\nversion = "2.11.3"\n\n'
            '[[package]]\nname = "python-dotenv"\nversion = "1.0.0"\n\n'
            '[[package]]\nname = "httpx"\nversion = "0.28.1"\n'
        )
        installed = {"pydantic": "2.11.3", "Python_Dotenv": "1.1.0"}

        mismatches = find_lock_mismatches(tmp_path, installed_version=installed.get)

        assert mismatches == [
            "Python_Dotenv installed=1.1.0 locked=1.0.0",
            "httpx installed=missing locked=0.28.1",
        ]


class TestHealthAndPid:
    """Tests for health probing and PID helpers."""

    def test_wildcard_host_probes_loopback(self) -> None:
        """A server bound to all interfaces is probed on loopback."""
        assert build_health_url("0.0.0.0", 8001) == "http://127.0.0.1:8001/health_check"

    def test_service_url_maps_to_its_health_url(self) -> None:
        """The health check sits on the same host and port as the URL a caller uses."""
        assert health_url_for("http://localhost:8001/api/") == "http://localhost:8001/health_check"

    def test_unreachable_server_is_not_healthy(self) -> None:
        """A closed port is reported as unhealthy instead of raising."""
        assert is_healthy(build_health_url("127.0.0.1", _free_port()), timeout_seconds=0.5) is False

    def test_invalid_pid_file_reads_as_none(self, tmp_path: Path) -> None:
        """A PID file with garbage content is treated as missing."""
        pid_file = tmp_path / "x.pid"
        pid_file.write_text("not-a-pid")

        assert read_pid(pid_file) is None


class TestServerLifecycle:
    """Tests that start and stop a real throwaway HTTP server."""

    def test_up_twice_then_down_stops_the_process(self, tmp_path: Path) -> None:
        """The first start launches, the second sees it healthy, and stop kills it."""
        port = _free_port()
        spec = _build_spec(tmp_path, (sys.executable, "-c", HEALTH_SERVER_SCRIPT, str(port)), port)

        try:
            assert ensure_server_running(spec).startswith("STARTED fake pid=")
            pid = read_pid(spec.pid_file)
            assert ensure_server_running(spec).startswith("ALREADY RUNNING fake")
        finally:
            stop_message = stop_server(spec)

        assert stop_message == f"STOPPED fake pid={pid}"
        assert pid is not None and is_process_alive(pid) is False
        assert spec.pid_file.exists() is False

    def test_process_that_exits_reports_log_tail(self, tmp_path: Path) -> None:
        """A server that crashes on startup raises with its last log lines."""
        port = _free_port()
        command = (sys.executable, "-c", "print('boom: missing setting'); raise SystemExit(3)")
        spec = _build_spec(tmp_path, command, port)

        with pytest.raises(ServerStartError, match="exited with code 3") as error:
            ensure_server_running(spec)

        assert "boom: missing setting" in str(error.value)
        assert spec.pid_file.exists() is False

    def test_busy_port_fails_without_starting(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Another process on the port is a failure; nothing is launched and the port is never changed."""
        monkeypatch.setattr(dev_workflow, "is_healthy", lambda url: False)
        with socket.socket() as other_process:
            other_process.bind(("127.0.0.1", 0))
            other_process.listen()
            port = int(other_process.getsockname()[1])
            spec = _build_spec(tmp_path, (sys.executable, "-c", "pass"), port)

            with pytest.raises(ServerStartError, match=f"port {port} is in use by another process"):
                ensure_server_running(spec)

        assert spec.pid_file.exists() is False

    def test_down_without_pid_file_reports_not_running(self, tmp_path: Path) -> None:
        """Stopping when nothing was started is a no-op message."""
        port = _free_port()
        spec = _build_spec(tmp_path, (sys.executable, "-c", "pass"), port)

        assert stop_server(spec) == "NOT RUNNING fake"

    def test_down_leaves_a_server_it_did_not_start(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Stopping reports, but does not touch, a healthy server without a tracked PID."""
        spec = _build_spec(tmp_path, (sys.executable, "-c", "pass"), 8001)
        monkeypatch.setattr(dev_workflow, "is_healthy", lambda url: True)

        assert stop_server(spec).startswith("NOT STARTED BY inv up: fake answers at")

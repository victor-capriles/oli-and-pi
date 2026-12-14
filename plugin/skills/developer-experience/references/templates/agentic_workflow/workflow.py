"""Local environment checks and server lifecycle for ``inv doctor``, ``inv up``, and ``inv down``.

This module reports whether the active Python environment matches the
repository, and it starts or stops this repo's server as a background process
with a PID file and a log file under ``.local/``. Other repos' servers are
started from their own clones.

It exists so AI agents and developers run one command instead of following
prose steps. Every check that does not pass carries a hint that names the next
step, which removes guessing about environments, proxies, and ports.

Checks return ``CheckResult`` values and never print; ``tasks.py`` prints them
and sets the exit code. Health probes bypass HTTP proxies because a corporate
proxy cannot reach localhost.

The server is started from the repository root with the interpreter that runs
Invoke, so it inherits the active environment. Its port is fixed by the caller
of ``inv up``; a busy port is a failure, never a reason to pick another one.
This module does not install packages, create environments, or edit ``.env``.
"""

import json
import os
import platform
import re
import signal
import socket
import subprocess
import time
import tomllib
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import Enum
from importlib import metadata as importlib_metadata
from pathlib import Path
from urllib.parse import urlsplit

HEALTH_TIMEOUT_SECONDS = 2.0
POLL_INTERVAL_SECONDS = 0.5
STOP_TIMEOUT_SECONDS = 10.0
LOG_TAIL_LINES = 20
WRONG_ENV_HINT = (
    "ask the developer which env to activate, or to run `poetry install` if this is the right env; "
    "do not install packages yourself"
)


class CheckStatus(str, Enum):
    """Outcome category of one doctor check."""

    PASS = "PASS"
    WARN = "WARN"
    FAIL = "FAIL"


@dataclass(frozen=True, slots=True)
class CheckResult:
    """Outcome of one doctor check.

    Attributes:
        name: Short label of what was checked.
        status: Whether the check passed, warned, or failed.
        detail: Observed value; never a secret.
        hint: Next step for the reader when the check did not pass.
    """

    name: str
    status: CheckStatus
    detail: str
    hint: str = ""


@dataclass(frozen=True, slots=True)
class ServerSpec:
    """How to start, probe, and track one local background server.

    Attributes:
        name: Display name used in messages.
        command: Command that runs the server in the foreground.
        cwd: Working directory for the command.
        health_url: URL that returns ``{"status": "ok"}`` when the server is ready.
        pid_file: File that stores the background process ID.
        log_file: File that receives the server's stdout and stderr.
        startup_timeout_seconds: How long to wait for the health check to pass.
        extra_env: Environment variables added on top of the current environment.
    """

    name: str
    command: tuple[str, ...]
    cwd: Path
    health_url: str
    pid_file: Path
    log_file: Path
    startup_timeout_seconds: float = 30.0
    extra_env: Mapping[str, str] = field(default_factory=dict)


class ServerStartError(RuntimeError):
    """Raised when a background server cannot be started or is unhealthy."""


def format_check_result(result: CheckResult) -> str:
    """Format one check result as a PASS/WARN/FAIL line with an optional hint line."""
    line = f"{result.status.value} {result.name}: {result.detail}"
    if result.status is CheckStatus.PASS or not result.hint:
        return line
    return f"{line}\n     -> {result.hint}"


def has_failures(results: Sequence[CheckResult]) -> bool:
    """Return whether any check result failed."""
    return any(result.status is CheckStatus.FAIL for result in results)


def _canonicalize_name(name: str) -> str:
    """Normalize a distribution name the way packaging tools compare them."""
    return re.sub(r"[-_.]+", "-", name).lower()


def _load_toml(path: Path) -> dict[str, object]:
    """Load one TOML file into a dictionary."""
    with path.open("rb") as toml_file:
        return tomllib.load(toml_file)


def _read_poetry_dependencies(pyproject_path: Path) -> dict[str, object]:
    """Return the ``[tool.poetry.dependencies]`` table, or an empty one when absent."""
    tool_section = _load_toml(pyproject_path).get("tool")
    if not isinstance(tool_section, dict):
        return {}
    poetry_section = tool_section.get("poetry")
    if not isinstance(poetry_section, dict):
        return {}
    dependencies = poetry_section.get("dependencies")
    return dependencies if isinstance(dependencies, dict) else {}


def read_required_python(pyproject_path: Path) -> str | None:
    """Return the Python constraint declared for Poetry, or None when absent."""
    required = _read_poetry_dependencies(pyproject_path).get("python")
    return required if isinstance(required, str) else None


def check_python_version(required: str | None, current: str | None = None) -> CheckResult:
    """Compare the running Python version with an exact version pin.

    Args:
        required: Constraint from pyproject.toml; only exact ``X.Y.Z`` pins are enforced.
        current: Running version; defaults to the interpreter running this code.

    Returns:
        The check result.
    """
    running = current or platform.python_version()
    if required is None or not re.fullmatch(r"\d+\.\d+\.\d+", required):
        return CheckResult("python", CheckStatus.PASS, f"{running} (constraint {required!r} not enforced)")
    if running == required:
        return CheckResult("python", CheckStatus.PASS, running)
    return CheckResult("python", CheckStatus.FAIL, f"running {running}, pyproject requires {required}", WRONG_ENV_HINT)


def _read_locked_versions(lock_path: Path) -> dict[str, str]:
    """Return locked versions keyed by canonical distribution name."""
    packages = _load_toml(lock_path).get("package")
    if not isinstance(packages, list):
        return {}
    locked: dict[str, str] = {}
    for package in packages:
        if (
            isinstance(package, dict)
            and isinstance(package.get("name"), str)
            and isinstance(package.get("version"), str)
        ):
            locked[_canonicalize_name(package["name"])] = package["version"]
    return locked


def _installed_version(distribution: str) -> str | None:
    """Return the installed version of a distribution, or None when it is missing."""
    try:
        return importlib_metadata.version(distribution)
    except importlib_metadata.PackageNotFoundError:
        return None


def find_lock_mismatches(
    project_root: Path,
    installed_version: Callable[[str], str | None] = _installed_version,
) -> list[str]:
    """List direct dependencies whose installed version differs from poetry.lock.

    Args:
        project_root: Repository root containing pyproject.toml and poetry.lock.
        installed_version: Lookup for installed versions; replaceable in tests.

    Returns:
        One ``name installed=X locked=Y`` entry per mismatch.
    """
    locked = _read_locked_versions(project_root / "poetry.lock")
    mismatches: list[str] = []
    for dependency in _read_poetry_dependencies(project_root / "pyproject.toml"):
        if dependency == "python":
            continue
        locked_version = locked.get(_canonicalize_name(dependency))
        current_version = installed_version(dependency)
        if locked_version != current_version:
            mismatches.append(
                f"{dependency} installed={current_version or 'missing'} locked={locked_version or 'missing'}"
            )
    return mismatches


def check_locked_dependencies(project_root: Path) -> CheckResult:
    """Check that direct dependencies match poetry.lock."""
    mismatches = find_lock_mismatches(project_root)
    if not mismatches:
        return CheckResult("dependencies", CheckStatus.PASS, "direct dependencies match poetry.lock")
    return CheckResult("dependencies", CheckStatus.FAIL, "; ".join(mismatches), WRONG_ENV_HINT)


def build_health_url(host: str, port: int) -> str:
    """Build the local health-check URL, probing loopback when the server binds all interfaces."""
    probe_host = "127.0.0.1" if host in {"", "0.0.0.0"} else host
    return f"http://{probe_host}:{port}/health_check"


def health_url_for(service_url: str) -> str:
    """Return the health-check URL on the same scheme, host, and port as a service URL."""
    parts = urlsplit(service_url)
    return f"{parts.scheme}://{parts.netloc}/health_check"


def is_healthy(url: str, timeout_seconds: float = HEALTH_TIMEOUT_SECONDS) -> bool:
    """Return whether the URL answers HTTP 200 with ``{"status": "ok"}``, bypassing proxies."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url, timeout=timeout_seconds) as response:
            body = json.loads(response.read())
    except (OSError, ValueError):
        return False
    return isinstance(body, dict) and body.get("status") == "ok"


def is_port_in_use(url: str, timeout_seconds: float = HEALTH_TIMEOUT_SECONDS) -> bool:
    """Return whether something accepts TCP connections on the URL's host and port."""
    parts = urlsplit(url)
    try:
        with socket.create_connection((parts.hostname or "127.0.0.1", parts.port or 80), timeout=timeout_seconds):
            return True
    except OSError:
        return False


def read_pid(pid_file: Path) -> int | None:
    """Return the PID stored in the file, or None when the file is missing or invalid."""
    try:
        return int(pid_file.read_text().strip())
    except (OSError, ValueError):
        return None


def is_process_alive(pid: int) -> bool:
    """Return whether a process with this PID exists, reaping it first if it is an exited child."""
    try:
        reaped_pid, _ = os.waitpid(pid, os.WNOHANG)
    except ChildProcessError:
        reaped_pid = 0  # Not a child of this process; probe with a signal instead.
    if reaped_pid == pid:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def tail_file(path: Path, line_count: int = LOG_TAIL_LINES) -> str:
    """Return the last lines of a text file, or an empty string when it is missing."""
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return ""
    return "\n".join(lines[-line_count:])


def _launch(spec: ServerSpec) -> subprocess.Popen[bytes]:
    """Launch the server in its own process group with output redirected to the log file."""
    spec.log_file.parent.mkdir(parents=True, exist_ok=True)
    with spec.log_file.open("wb") as log_file:
        return subprocess.Popen(
            list(spec.command),
            cwd=spec.cwd,
            env={**os.environ, **spec.extra_env},
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )


def _terminate_child(process: subprocess.Popen[bytes]) -> None:
    """Stop a child process group started by this module and reap it."""
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=STOP_TIMEOUT_SECONDS)
    except ProcessLookupError:
        return
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()


def _startup_failure(spec: ServerSpec, reason: str) -> ServerStartError:
    """Build a start error that includes the end of the server log."""
    return ServerStartError(f"{spec.name} {reason}. Last log lines ({spec.log_file}):\n{tail_file(spec.log_file)}")


def start_server(spec: ServerSpec) -> int:
    """Start the server in the background and wait until its health check passes.

    Args:
        spec: Server to start.

    Returns:
        The background process ID.

    Raises:
        ServerStartError: If the process exits early or never becomes healthy.
    """
    process = _launch(spec)
    spec.pid_file.write_text(str(process.pid))
    deadline = time.monotonic() + spec.startup_timeout_seconds
    while time.monotonic() < deadline:
        exit_code = process.poll()
        if exit_code is not None:
            spec.pid_file.unlink(missing_ok=True)
            raise _startup_failure(spec, f"exited with code {exit_code}")
        if is_healthy(spec.health_url):
            return process.pid
        time.sleep(POLL_INTERVAL_SECONDS)
    _terminate_child(process)
    spec.pid_file.unlink(missing_ok=True)
    raise _startup_failure(spec, f"was not healthy at {spec.health_url} after {spec.startup_timeout_seconds:.0f}s")


def ensure_server_running(spec: ServerSpec) -> str:
    """Start the server unless it is already healthy.

    Args:
        spec: Server to start.

    Returns:
        A one-line status message.

    Raises:
        ServerStartError: If a tracked process is unhealthy, the port is taken, or the start fails.
    """
    if is_healthy(spec.health_url):
        return f"ALREADY RUNNING {spec.name} {spec.health_url}"
    pid = read_pid(spec.pid_file)
    if pid is not None and is_process_alive(pid):
        raise _startup_failure(spec, f"pid={pid} is running but not healthy; run `inv down`, then `inv up`")
    if is_port_in_use(spec.health_url):
        port = urlsplit(spec.health_url).port
        raise ServerStartError(
            f"{spec.name}: port {port} is in use by another process\n"
            f"     -> find it with `lsof -i :{port}`; stop it, or ask the developer. inv up never changes ports"
        )
    pid = start_server(spec)
    return f"STARTED {spec.name} pid={pid} {spec.health_url} (log: {spec.log_file})"


def stop_server(spec: ServerSpec) -> str:
    """Stop the background server recorded in the PID file.

    Args:
        spec: Server to stop.

    Returns:
        A one-line status message.
    """
    pid = read_pid(spec.pid_file)
    if pid is None or not is_process_alive(pid):
        spec.pid_file.unlink(missing_ok=True)
        if is_healthy(spec.health_url):
            return f"NOT STARTED BY inv up: {spec.name} answers at {spec.health_url}; stop it where it was started"
        return f"NOT RUNNING {spec.name}"
    if os.getpgid(pid) != pid:
        spec.pid_file.unlink(missing_ok=True)
        return f"NOT RUNNING {spec.name} (stale pid file removed)"
    os.killpg(pid, signal.SIGTERM)
    deadline = time.monotonic() + STOP_TIMEOUT_SECONDS
    while is_process_alive(pid) and time.monotonic() < deadline:
        time.sleep(POLL_INTERVAL_SECONDS)
    if is_process_alive(pid):
        os.killpg(pid, signal.SIGKILL)
    spec.pid_file.unlink(missing_ok=True)
    return f"STOPPED {spec.name} pid={pid}"

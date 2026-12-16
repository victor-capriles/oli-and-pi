"""Unit tests for the doctor checks and the dependency checks behind `inv up`."""

from pathlib import Path
from unittest import mock

import pytest

from agentic_workflow import doctor
from agentic_workflow.agentic_config import RepoEntry
from agentic_workflow.workflow import CheckResult, CheckStatus

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SERVICE_URL = "http://localhost:8001/api/"
HEALTH_URL = "http://localhost:8001/health_check"
REQUIRED = doctor.Dependency("example-api", "example-api", "EXAMPLE_API_URL", "tool calls")
OPTIONAL = doctor.Dependency("example-agent", "example-agent", "AGENT_URL", "agent questions", required=False)
REQUIRED_ENTRY = RepoEntry(Path("/repos/example-api"), "dev")
OWN_ENTRY = RepoEntry(PROJECT_ROOT, "dev")


class TestCheckLangfuse:
    """Tests for the Langfuse credentials check."""

    def test_missing_keys_report_names_only(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Missing variables are listed by name."""
        monkeypatch.setenv("LANGFUSE_HOST", "https://langfuse.example")
        monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
        monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
        with mock.patch.object(doctor, "load_app_secrets"):
            result = doctor.check_langfuse()

        assert (result.status, result.detail) == (CheckStatus.FAIL, "missing LANGFUSE_PUBLIC_KEY, LANGFUSE_SECRET_KEY")

    def test_secret_loading_failure_names_the_error_type(self) -> None:
        """A loader failure reports the exception type, not its message."""
        with mock.patch.object(doctor, "load_app_secrets", side_effect=OSError("secret detail")):
            result = doctor.check_langfuse()

        assert result.detail == "secret loading failed: OSError"

    def test_authenticated_client_passes_with_debug_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A client that authenticates passes, and Langfuse debug logging is turned off first."""
        for name in doctor.LANGFUSE_ENV_VARS:
            monkeypatch.setenv(name, "value")
        monkeypatch.setenv("LANGFUSE_DEBUG", "true")
        monkeypatch.setenv("LANGFUSE_TRACING_ENVIRONMENT", "development")
        client = mock.Mock()
        client.auth_check.return_value = True
        with (
            mock.patch.object(doctor, "load_app_secrets"),
            mock.patch.object(doctor, "create_langfuse_client", return_value=client),
        ):
            result = doctor.check_langfuse()

        assert result == CheckResult("langfuse", CheckStatus.PASS, "auth ok, environment=development")
        assert doctor.os.environ["LANGFUSE_DEBUG"] == "false"

    def test_rejected_credentials_fail(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """A client whose auth check returns False fails."""
        for name in doctor.LANGFUSE_ENV_VARS:
            monkeypatch.setenv(name, "value")
        client = mock.Mock()
        client.auth_check.return_value = False
        with (
            mock.patch.object(doctor, "load_app_secrets"),
            mock.patch.object(doctor, "create_langfuse_client", return_value=client),
        ):
            result = doctor.check_langfuse()

        assert result.detail == "credentials rejected"


class TestCheckDependency:
    """Tests for the per-dependency status check."""

    def test_required_down_reports_the_status_and_startup_guidance(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A required service that is down reports the caller's status and startup guidance."""
        monkeypatch.setenv("EXAMPLE_API_URL", SERVICE_URL)
        with mock.patch.object(doctor, "is_healthy", return_value=False):
            result = doctor.check_dependency(REQUIRED, {"example-api": REQUIRED_ENTRY}, CheckStatus.FAIL)

        assert (result.status, result.detail) == (CheckStatus.FAIL, f"not running at {HEALTH_URL}")
        assert result.hint == (
            f"needed for tool calls; follow the documented startup instructions in {REQUIRED_ENTRY.path}"
        )

    def test_optional_down_only_warns_and_points_to_the_skill(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """An optional service never fails; without an entry the hint names the setup skill."""
        monkeypatch.setenv("AGENT_URL", SERVICE_URL)
        with mock.patch.object(doctor, "is_healthy", return_value=False):
            result = doctor.check_dependency(OPTIONAL, {}, CheckStatus.FAIL)

        assert result.status is CheckStatus.WARN
        assert "no `example-agent` entry" in result.hint
        assert "agentic-config" in result.hint

    def test_unset_url_asks_the_developer(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """An unset URL variable is reported by name."""
        monkeypatch.delenv("EXAMPLE_API_URL", raising=False)

        result = doctor.check_dependency(REQUIRED, {}, CheckStatus.WARN)

        assert (result.status, result.detail) == (CheckStatus.WARN, "EXAMPLE_API_URL is not set")

    def test_healthy_dependency_passes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """The health check is probed on the host and port the caller uses."""
        monkeypatch.setenv("EXAMPLE_API_URL", SERVICE_URL)
        with mock.patch.object(doctor, "is_healthy", return_value=True) as healthy:
            result = doctor.check_dependency(REQUIRED, {}, CheckStatus.FAIL)

        assert result == CheckResult("example-api", CheckStatus.PASS, f"healthy at {HEALTH_URL}")
        healthy.assert_called_once_with(HEALTH_URL)

    def test_only_required_dependencies_need_an_entry(self) -> None:
        """This repo and its required services must be in the agentic config; optional ones need not."""
        with mock.patch.object(doctor, "DEPENDENCIES", (REQUIRED, OPTIONAL)):
            assert doctor.required_repos() == (doctor.THIS_REPO, "example-api")


class TestRunChecks:
    """Tests for check ordering, skipping, and the up checks."""

    def test_order_without_lockfile_tracing_or_registry(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The default doctor runs without package manager files or tracing configuration."""
        for name in doctor.LANGFUSE_ENV_VARS:
            monkeypatch.delenv(name, raising=False)
        config_failure = CheckResult("agentic config", CheckStatus.FAIL, f"no entry for {doctor.THIS_REPO}")
        with (
            mock.patch.object(doctor, "DEPENDENCIES", (REQUIRED,)),
            mock.patch.object(doctor, "load_dotenv"),
            mock.patch.object(doctor, "check_langfuse") as langfuse_check,
            mock.patch.object(doctor, "check_agentic_config", return_value=(config_failure, {})),
            mock.patch.object(doctor, "check_git_state") as git_check,
            mock.patch.object(
                doctor, "check_dependency", return_value=CheckResult("example-api", CheckStatus.WARN, "")
            ),
        ):
            results = doctor.run_doctor_checks(tmp_path)

        langfuse_check.assert_not_called()
        git_check.assert_not_called()
        assert [result.name for result in results] == [
            "python",
            "dependencies",
            "agentic config",
            "git",
            "example-api",
        ]
        assert results[1].status is CheckStatus.WARN
        assert results[1].detail == "project dependency check is not configured"
        assert (results[2].status, results[3].status) == (CheckStatus.FAIL, CheckStatus.WARN)

    def test_configured_tracing_is_checked(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Partial tracing configuration triggers a diagnostic instead of silently skipping the check."""
        for name in doctor.LANGFUSE_ENV_VARS:
            monkeypatch.delenv(name, raising=False)
        monkeypatch.setenv("LANGFUSE_HOST", "https://trace.example")
        trace_failure = CheckResult("langfuse", CheckStatus.FAIL, "missing credentials")
        config_result = CheckResult("agentic config", CheckStatus.FAIL, "no entry")
        with (
            mock.patch.object(doctor, "load_dotenv"),
            mock.patch.object(doctor, "check_langfuse", return_value=trace_failure) as trace_check,
            mock.patch.object(doctor, "check_agentic_config", return_value=(config_result, {})),
        ):
            results = doctor.run_doctor_checks(PROJECT_ROOT)

        trace_check.assert_called_once_with()
        assert trace_failure in results

    def test_doctor_loads_env_like_the_app_and_warns_on_dependencies(self) -> None:
        """`.env` is loaded with the app's override, git uses the base branch, and dependencies only warn."""
        config_ok = CheckResult("agentic config", CheckStatus.PASS, "config.yaml")
        env_failure = CheckResult("dependencies", CheckStatus.FAIL, "project environment is out of sync")
        with (
            mock.patch.object(doctor, "DEPENDENCIES", (REQUIRED,)),
            mock.patch.object(doctor, "check_project_environment", return_value=[env_failure]) as environment_check,
            mock.patch.object(doctor, "load_dotenv") as load_env,
            mock.patch.object(doctor, "LANGFUSE_ENV_VARS", ()),
            mock.patch.object(doctor, "check_agentic_config", return_value=(config_ok, {doctor.THIS_REPO: OWN_ENTRY})),
            mock.patch.object(doctor, "check_git_state", return_value=CheckResult("git", CheckStatus.PASS, "")) as git,
            mock.patch.object(doctor, "check_dependency") as dependency_check,
        ):
            results = doctor.run_doctor_checks(PROJECT_ROOT)

        environment_check.assert_called_once_with(PROJECT_ROOT)
        assert results[0] == env_failure
        load_env.assert_called_once_with(PROJECT_ROOT / ".env", override=doctor.DOTENV_OVERRIDE)
        git.assert_called_once_with(PROJECT_ROOT, "dev")
        assert dependency_check.call_args.args[2] is CheckStatus.WARN

    def test_up_checks_fail_on_required_dependencies(self) -> None:
        """`inv up` checks each dependency with FAIL as the down status."""
        with (
            mock.patch.object(doctor, "DEPENDENCIES", (REQUIRED,)),
            mock.patch.object(doctor, "load_dotenv"),
            mock.patch.object(doctor, "check_agentic_config", return_value=(mock.Mock(), {})),
            mock.patch.object(doctor, "check_dependency") as dependency_check,
        ):
            doctor.run_up_checks(PROJECT_ROOT)

        dependency_check.assert_called_once_with(REQUIRED, {}, CheckStatus.FAIL)

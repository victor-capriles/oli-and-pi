"""Doctor checks for this repo's local developer workflow.

``inv doctor`` checks the project environment, local config, Git state, and the
health of configured services. It checks Langfuse when
tracing variables are present. ``inv up`` uses the dependency checks before
starting this repository's server.

A required dependency is a warning in doctor, because this repo's unit tests
run without it, and a failure in ``inv up``. Dependencies are started from
their own repos, found through the agentic config. This module never starts
servers and never prints secret values.
"""

import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from dotenv import load_dotenv

from .agentic_config import SETUP_HINT, RepoEntry, check_agentic_config, check_git_state
from .workflow import (
    CheckResult,
    CheckStatus,
    health_url_for,
    is_healthy,
)

if TYPE_CHECKING:
    from langfuse import Langfuse

# TEMPLATE: this repo's name in the agentic config (last part of its git remote URL).
THIS_REPO = "my-repo"
# TEMPLATE: the `override` value of the app's own `load_dotenv` call; False when the app does not choose.
DOTENV_OVERRIDE = False
LANGFUSE_ENV_VARS = ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY", "LANGFUSE_HOST")


@dataclass(frozen=True, slots=True)
class Dependency:
    """A service this repo calls that runs from another local clone.

    Attributes:
        name: Display name in doctor output.
        repo: The service repo's name in the agentic config.
        url_env: Environment variable that holds the URL this repo calls.
        purpose: What needs the service, shown in the hint when it is down.
        required: Whether ``inv up`` fails when the service is down.
    """

    name: str
    repo: str
    url_env: str
    purpose: str
    required: bool = True


# TEMPLATE: one entry per service this repo calls; empty when it calls none.
DEPENDENCIES: tuple[Dependency, ...] = ()


def load_dotenv_file(project_root: Path) -> None:
    """Load ``<project_root>/.env`` the way the app does."""
    load_dotenv(project_root / ".env", override=DOTENV_OVERRIDE)


def load_app_secrets() -> None:
    """Load secrets into the environment the way the app does at startup.

    TEMPLATE: call the app's secret loader if the project uses one.
    Leave the body empty when every secret comes from ``.env``.
    """


def create_langfuse_client() -> "Langfuse":
    """Create the Langfuse client from the environment.

    TEMPLATE: use the app's own client factory instead when it has one, for
    example to apply proxy settings.
    """
    from langfuse import Langfuse

    return Langfuse()


def missing_langfuse_vars() -> list[str]:
    """Return the names of Langfuse variables that are unset."""
    return [name for name in LANGFUSE_ENV_VARS if not os.getenv(name)]


def check_langfuse() -> CheckResult:
    """Load secrets like the app does, then check that Langfuse credentials authenticate.

    Returns:
        The check result. Only variable names are reported, never values.
    """
    try:
        load_app_secrets()
    except Exception as e:  # secret loaders raise without a shared base type
        return CheckResult(
            "langfuse",
            CheckStatus.FAIL,
            f"secret loading failed: {type(e).__name__}",
            "check the project's secret configuration",
        )

    missing = missing_langfuse_vars()
    if missing:
        return CheckResult(
            "langfuse",
            CheckStatus.FAIL,
            f"missing {', '.join(missing)}",
            "confirm the project's Langfuse settings with the developer",
        )

    # Langfuse debug logging prints the public key, so keep it off for this process.
    os.environ["LANGFUSE_DEBUG"] = "false"
    try:
        is_authenticated = bool(create_langfuse_client().auth_check())
    except Exception as e:  # Langfuse SDK raises transport and API errors without a shared base type
        return CheckResult(
            "langfuse",
            CheckStatus.FAIL,
            f"auth check failed: {type(e).__name__}",
            "ask the developer to check LANGFUSE_HOST and any proxy settings",
        )
    if not is_authenticated:
        return CheckResult(
            "langfuse", CheckStatus.FAIL, "credentials rejected", "ask the developer to check the Langfuse keys"
        )
    environment = os.getenv("LANGFUSE_TRACING_ENVIRONMENT", "default")
    return CheckResult("langfuse", CheckStatus.PASS, f"auth ok, environment={environment}")


def check_dependency(dependency: Dependency, entries: dict[str, RepoEntry], down_status: CheckStatus) -> CheckResult:
    """Check whether a service this repo calls is healthy; point to its startup instructions if needed.

    Args:
        dependency: Service to check.
        entries: Agentic config entries used to find the dependency's checkout.
        down_status: Status when a required service is unset or down; optional ones always WARN.

    Returns:
        The check result.
    """
    status = down_status if dependency.required else CheckStatus.WARN
    service_url = os.getenv(dependency.url_env)
    if not service_url:
        return CheckResult(
            dependency.name, status, f"{dependency.url_env} is not set", "ask the developer to set it in .env"
        )
    health_url = health_url_for(service_url)
    if is_healthy(health_url):
        return CheckResult(dependency.name, CheckStatus.PASS, f"healthy at {health_url}")
    entry = entries.get(dependency.repo)
    start = entry.up_hint() if entry else f"no `{dependency.repo}` entry in the agentic config; {SETUP_HINT}"
    hint = f"needed for {dependency.purpose}; {start}"
    return CheckResult(dependency.name, status, f"not running at {health_url}", hint)


def required_repos() -> tuple[str, ...]:
    """Return the repos that must have an agentic config entry: this one and every required dependency."""
    return (THIS_REPO, *(dependency.repo for dependency in DEPENDENCIES if dependency.required))


def run_up_checks(project_root: Path) -> list[CheckResult]:
    """Check the required services before ``inv up`` starts this repo's server.

    Args:
        project_root: Repository root containing ``.env``.

    Returns:
        One result per dependency; a required one that is down is a FAIL.
    """
    load_dotenv_file(project_root)
    _, entries = check_agentic_config(required_repos())
    return [check_dependency(dependency, entries, CheckStatus.FAIL) for dependency in DEPENDENCIES]


def check_project_environment(project_root: Path) -> list[CheckResult]:
    """Report the current interpreter and the project's dependency checks.

    TEMPLATE: extend this function with the project's read-only checks when it
    has a declared Python version or a way to verify its dependencies.
    """
    return [
        CheckResult("python", CheckStatus.PASS, f"running {platform.python_version()}"),
        CheckResult(
            "dependencies",
            CheckStatus.WARN,
            "project dependency check is not configured",
            f"see the local setup instructions in {project_root}",
        ),
    ]


def run_doctor_checks(project_root: Path) -> list[CheckResult]:
    """Run every doctor check in order.

    Args:
        project_root: Repository root.

    Returns:
        One result per check, in the order they should be printed.
    """
    load_dotenv_file(project_root)
    results = check_project_environment(project_root)
    if any(os.getenv(name) for name in LANGFUSE_ENV_VARS):
        results.append(check_langfuse())
    config_result, entries = check_agentic_config(required_repos())
    own_entry = entries.get(THIS_REPO)
    if own_entry:
        git_result = check_git_state(project_root, own_entry.base_branch)
    else:
        git_result = CheckResult("git", CheckStatus.WARN, f"skipped: no {THIS_REPO} entry in the agentic config")

    results.extend((config_result, git_result))
    results.extend(check_dependency(dependency, entries, CheckStatus.WARN) for dependency in DEPENDENCIES)
    return results

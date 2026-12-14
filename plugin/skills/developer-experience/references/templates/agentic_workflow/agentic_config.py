"""Read the developer's agentic config and report this repo's git state.

``~/.config/agentic/config.yaml`` is one file per machine, never committed, and
written by the ``agentic-config`` skill. It says where each local repo is
cloned, which conda env it uses, and its base branch. ``inv doctor`` reads it so
a hint can name the exact folder and env of a dependency that is not running,
and so doctor can compare this repo with its base branch.

Git state is only reported, never changed: this module does not fetch, pull, or
switch branches, so "behind" counts are as of the developer's last fetch.
"""

import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

import yaml

from .workflow import CheckResult, CheckStatus

CONFIG_PATH = Path.home() / ".config" / "agentic" / "config.yaml"
SETUP_HINT = (
    "ask the developer to load the `agentic-config` skill to create or update ~/.config/agentic/config.yaml"
)
GIT_HINT = "as of the last fetch; fetch, merge, rebase or switch branches only when the developer asks"
STALE_FETCH_SECONDS = 24 * 60 * 60
GIT_TIMEOUT_SECONDS = 10.0
ENTRY_FIELDS = ("path", "conda_env", "base_branch")


@dataclass(frozen=True, slots=True)
class RepoEntry:
    """One repo in the agentic config.

    Attributes:
        path: Root of the local clone.
        conda_env: Conda env that runs the repo's tasks.
        base_branch: Branch the repo's work is based on, e.g. ``dev`` or ``main``.
    """

    path: Path
    conda_env: str
    base_branch: str

    def up_hint(self) -> str:
        """Return the command that starts this repo's server."""
        return f"in {self.path} run: conda activate {self.conda_env} && poetry run inv up"


class AgenticConfigError(ValueError):
    """Raised when the agentic config is missing or malformed."""


def load_repo_entries(config_path: Path = CONFIG_PATH) -> dict[str, RepoEntry]:
    """Load every repo entry from the agentic config.

    Args:
        config_path: Location of the config file.

    Returns:
        Entries keyed by repo name (last part of the git remote URL).

    Raises:
        AgenticConfigError: If the file is missing, not YAML, or an entry lacks a field.
    """
    try:
        data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise AgenticConfigError(f"{config_path} not found") from e
    except yaml.YAMLError as e:
        raise AgenticConfigError(f"{config_path} is not valid YAML") from e
    repos = data.get("repos") if isinstance(data, dict) else None
    if not isinstance(repos, dict):
        raise AgenticConfigError(f"{config_path} has no `repos` mapping")
    entries: dict[str, RepoEntry] = {}
    for name, raw in repos.items():
        if not isinstance(raw, dict) or not all(isinstance(raw.get(key), str) and raw[key] for key in ENTRY_FIELDS):
            raise AgenticConfigError(f"entry {name!r} needs {', '.join(ENTRY_FIELDS)}")
        entries[str(name)] = RepoEntry(Path(raw["path"]).expanduser(), raw["conda_env"], raw["base_branch"])
    return entries


def check_agentic_config(
    required: tuple[str, ...], config_path: Path = CONFIG_PATH
) -> tuple[CheckResult, dict[str, RepoEntry]]:
    """Check that the agentic config exists and has the required entries.

    Args:
        required: Repo names this repo needs in the config.
        config_path: Location of the config file.

    Returns:
        The check result and the entries that could be loaded.
    """
    try:
        entries = load_repo_entries(config_path)
    except AgenticConfigError as e:
        return CheckResult("agentic config", CheckStatus.FAIL, str(e), SETUP_HINT), {}
    missing = [name for name in required if name not in entries]
    if missing:
        return (
            CheckResult("agentic config", CheckStatus.FAIL, f"no entry for {', '.join(missing)}", SETUP_HINT),
            entries,
        )
    return CheckResult("agentic config", CheckStatus.PASS, str(config_path)), entries


def _git(repo: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        timeout=GIT_TIMEOUT_SECONDS,
        check=True,
    )
    return completed.stdout.strip()


def _format_age(seconds: float) -> str:
    if seconds < 60 * 60:
        return f"{int(seconds // 60)}m ago"
    if seconds < STALE_FETCH_SECONDS:
        return f"{int(seconds // (60 * 60))}h ago"
    return f"{int(seconds // STALE_FETCH_SECONDS)}d ago"


def check_git_state(repo: Path, base_branch: str, now: float | None = None) -> CheckResult:
    """Compare the clone with its base branch; warn on anything that differs.

    Args:
        repo: Root of the local clone.
        base_branch: Branch from the agentic config.
        now: Current time as a Unix timestamp; defaults to the clock.

    Returns:
        PASS or WARN, never FAIL.
    """
    remote_base = f"origin/{base_branch}"
    try:
        branch = _git(repo, "rev-parse", "--abbrev-ref", "HEAD")
        changed = len(_git(repo, "status", "--porcelain").splitlines())
        fetch_head = repo / _git(repo, "rev-parse", "--git-path", "FETCH_HEAD")
    except (OSError, subprocess.SubprocessError) as e:
        return CheckResult("git", CheckStatus.WARN, f"could not read git state: {type(e).__name__}")
    try:
        behind: int | None = int(_git(repo, "rev-list", "--count", f"HEAD..{remote_base}"))
    except subprocess.CalledProcessError:
        behind = None
    fetch_age = (now or time.time()) - fetch_head.stat().st_mtime if fetch_head.exists() else None

    detail = ", ".join(
        [
            f"{branch} (base {base_branch})",
            f"{changed} uncommitted",
            f"{behind} behind {remote_base}" if behind is not None else f"{remote_base} not found",
            f"last fetch {_format_age(fetch_age)}" if fetch_age is not None else "never fetched",
        ]
    )
    is_current = (
        branch == base_branch
        and changed == 0
        and behind == 0
        and fetch_age is not None
        and fetch_age < STALE_FETCH_SECONDS
    )
    if is_current:
        return CheckResult("git", CheckStatus.PASS, detail)
    return CheckResult("git", CheckStatus.WARN, detail, GIT_HINT)

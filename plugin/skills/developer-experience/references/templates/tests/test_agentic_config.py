"""Unit tests for the agentic config reader and the git state check."""

import shutil
import subprocess
from pathlib import Path

import pytest

from agentic_workflow.agentic_config import (
    AgenticConfigError,
    RepoEntry,
    check_agentic_config,
    check_git_state,
    load_repo_entries,
)
from agentic_workflow.workflow import CheckStatus


def _write_config(tmp_path: Path, text: str) -> Path:
    config_path = tmp_path / "config.yaml"
    config_path.write_text(text, encoding="utf-8")
    return config_path


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


class TestLoadRepoEntries:
    """Tests for reading the config file."""

    def test_reads_entries(self, tmp_path: Path) -> None:
        """Each entry becomes a RepoEntry keyed by repo name."""
        config_path = _write_config(
            tmp_path,
            "repos:\n  example-api: { path: /repos/example-api, conda_env: example-env, base_branch: dev }\n",
        )

        assert load_repo_entries(config_path) == {"example-api": RepoEntry(Path("/repos/example-api"), "example-env", "dev")}

    def test_missing_file_raises(self, tmp_path: Path) -> None:
        """A missing file is a config error."""
        with pytest.raises(AgenticConfigError, match="not found"):
            load_repo_entries(tmp_path / "config.yaml")

    def test_entry_without_field_raises(self, tmp_path: Path) -> None:
        """An entry missing a field is a config error."""
        config_path = _write_config(tmp_path, "repos:\n  my-repo: { path: /repos/my-repo }\n")

        with pytest.raises(AgenticConfigError, match="my-repo"):
            load_repo_entries(config_path)

    def test_up_hint_names_folder_and_env(self) -> None:
        """The start command activates the entry's env in the entry's folder."""
        entry = RepoEntry(Path("/repos/example-api"), "example-env", "dev")

        assert entry.up_hint() == "in /repos/example-api run: conda activate example-env && poetry run inv up"


class TestCheckAgenticConfig:
    """Tests for the config doctor check."""

    def test_missing_entry_fails_with_skill_hint(self, tmp_path: Path) -> None:
        """A required repo without an entry fails and points to the skill."""
        config_path = _write_config(tmp_path, "repos:\n  a: { path: /a, conda_env: a, base_branch: dev }\n")

        result, entries = check_agentic_config(("a", "b"), config_path)

        assert result.status is CheckStatus.FAIL
        assert result.detail == "no entry for b"
        assert "agentic-config" in result.hint
        assert set(entries) == {"a"}

    def test_missing_file_fails(self, tmp_path: Path) -> None:
        """A missing file fails with no entries."""
        result, entries = check_agentic_config(("a",), tmp_path / "config.yaml")

        assert result.status is CheckStatus.FAIL
        assert entries == {}


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
class TestCheckGitState:
    """Tests for the git state check, against a real temporary clone."""

    @pytest.fixture
    def clone(self, tmp_path: Path) -> Path:
        """Create a bare origin with a `dev` branch and a clone of it."""
        origin = tmp_path / "origin.git"
        seed = tmp_path / "seed"
        clone = tmp_path / "clone"
        _git(tmp_path, "init", "--bare", "-b", "dev", str(origin))
        _git(tmp_path, "init", "-b", "dev", str(seed))
        _git(seed, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "--allow-empty", "-m", "init")
        _git(seed, "push", str(origin), "dev")
        _git(tmp_path, "clone", "-q", str(origin), str(clone))
        return clone

    def test_up_to_date_base_branch_passes(self, clone: Path) -> None:
        """A clean clone on its base branch, fetched recently, passes."""
        _git(clone, "fetch", "-q")

        result = check_git_state(clone, "dev")

        assert result.status is CheckStatus.PASS
        assert result.detail.startswith("dev (base dev), 0 uncommitted, 0 behind origin/dev, last fetch")

    def test_other_branch_and_changes_warn(self, clone: Path) -> None:
        """Another branch, uncommitted files and no fetch are reported as a warning."""
        _git(clone, "switch", "-q", "-c", "feature/x")
        (clone / "new.txt").write_text("x", encoding="utf-8")

        result = check_git_state(clone, "dev")

        assert result.status is CheckStatus.WARN
        assert result.detail == "feature/x (base dev), 1 uncommitted, 0 behind origin/dev, never fetched"

    def test_unknown_base_branch_warns(self, clone: Path) -> None:
        """A base branch without a local remote ref warns, never fails."""
        result = check_git_state(clone, "qa")

        assert result.status is CheckStatus.WARN
        assert "origin/qa not found" in result.detail

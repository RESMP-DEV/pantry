"""Fast unit tests for scripts/receipts.py."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from scripts import receipts

EXPECTED_TOP_LEVEL_FIELDS = {
    "schema_version",
    "mode",
    "recorded_at",
    "platform",
    "source_revision",
    "dirty",
    "scope",
    "checks",
    "passed",
}

EXPECTED_PLATFORM_FIELDS = {
    "system",
    "release",
    "machine",
    "python",
    "python_executable",
}


def _version_of(interpreter: str) -> str | None:
    """Return the version reported by interpreter, or None when unusable."""
    proc = subprocess.run(
        [interpreter, "-c", "import sys; print(sys.version.split()[0])"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() or None


def test_write_receipt_writes_the_documented_field_set(tmp_path: Path) -> None:
    path = receipts.write_receipt(
        tmp_path,
        "quality",
        scope={"proves": ["a claim"], "does_not_prove": ["a limit"]},
        checks=[{"name": "demo", "passed": True, "detail": "ok"}],
        passed=True,
    )
    assert path == receipts.receipt_path(tmp_path, "quality")
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert set(payload) == EXPECTED_TOP_LEVEL_FIELDS
    assert payload["schema_version"] == receipts.RECEIPT_SCHEMA_VERSION
    assert payload["mode"] == "quality"
    assert payload["passed"] is True
    assert payload["scope"] == {"proves": ["a claim"], "does_not_prove": ["a limit"]}
    assert payload["checks"] == [{"name": "demo", "passed": True, "detail": "ok"}]
    assert set(payload["platform"]) == EXPECTED_PLATFORM_FIELDS
    assert payload["platform"]["python"] == platform.python_version()
    assert payload["platform"]["python_executable"] == sys.executable
    assert isinstance(payload["dirty"], bool)
    recorded_at = datetime.fromisoformat(payload["recorded_at"])
    assert recorded_at.tzinfo is not None


def test_write_receipt_records_the_interpreter_that_ran_the_checks(
    tmp_path: Path,
) -> None:
    path = receipts.write_receipt(
        tmp_path,
        "test-fast",
        scope={"proves": [], "does_not_prove": []},
        checks=[],
        passed=True,
        python_version="3.12.16",
        python_executable="/opt/homebrew/opt/python@3.12/bin/python3.12",
    )
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["platform"]["python"] == "3.12.16"
    assert payload["platform"]["python_executable"] == (
        "/opt/homebrew/opt/python@3.12/bin/python3.12"
    )


def test_write_receipt_extra_adds_top_level_fields(tmp_path: Path) -> None:
    path = receipts.write_receipt(
        tmp_path,
        "pantry-check",
        scope={},
        checks=[],
        passed=False,
        extra={"recipes": [{"slug": "demo"}]},
    )
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["recipes"] == [{"slug": "demo"}]
    assert set(payload) == EXPECTED_TOP_LEVEL_FIELDS | {"recipes"}


def test_unlink_stale_receipt_removes_prior_pass(tmp_path: Path) -> None:
    path = receipts.receipt_path(tmp_path, "quality")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{"passed": true}\n', encoding="utf-8")
    assert path.exists()
    returned = receipts.unlink_stale_receipt(tmp_path, "quality")
    assert returned == path
    assert not path.exists()


def test_unlink_stale_receipt_is_idempotent_when_nothing_is_there(
    tmp_path: Path,
) -> None:
    path = receipts.unlink_stale_receipt(tmp_path, "quality")
    assert path == receipts.receipt_path(tmp_path, "quality")
    assert not path.exists()
    assert receipts.unlink_stale_receipt(tmp_path, "quality") == path
    assert not path.exists()


def test_unlink_stale_receipt_removes_a_dangling_symlink(tmp_path: Path) -> None:
    path = receipts.receipt_path(tmp_path, "quality")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(tmp_path / "missing.json")
    receipts.unlink_stale_receipt(tmp_path, "quality")
    assert not path.exists()
    assert not path.is_symlink()


def test_git_revision_state_reports_head_and_clean_tree(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(
        ["git", "-c", "init.defaultBranch=main", "init", "-q"], cwd=repo, check=True
    )
    subprocess.run(
        ["git", "config", "user.email", "test@example.com"], cwd=repo, check=True
    )
    subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
    subprocess.run(["git", "config", "commit.gpgsign", "false"], cwd=repo, check=True)
    (repo / "file.txt").write_text("hello\n", encoding="utf-8")
    subprocess.run(["git", "add", "file.txt"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)

    revision, dirty = receipts.git_revision_state(repo)
    assert revision is not None
    assert len(revision) == 40
    assert int(revision, 16) >= 0
    assert dirty is False

    (repo / "file.txt").write_text("changed\n", encoding="utf-8")
    dirty_revision, dirty_flag = receipts.git_revision_state(repo)
    assert dirty_revision == revision
    assert dirty_flag is True


def test_git_revision_state_outside_a_repo_is_none_and_dirty(
    tmp_path: Path,
) -> None:
    revision, dirty = receipts.git_revision_state(tmp_path)
    assert revision is None
    assert dirty is True


def test_resolve_python_interpreter_follows_the_shebang(tmp_path: Path) -> None:
    script = tmp_path / "fake-pytest"
    script.write_text("#!/usr/bin/python3\nprint('ok')\n", encoding="utf-8")
    script.chmod(0o755)
    interpreter, version = receipts.resolve_python_interpreter(str(script))
    assert interpreter == "/usr/bin/python3"
    assert version == _version_of("/usr/bin/python3")
    assert version is not None


def test_resolve_python_interpreter_falls_back_to_path_python3(
    tmp_path: Path,
) -> None:
    script = tmp_path / "not-a-python"
    script.write_text("no shebang here\n", encoding="utf-8")
    interpreter, version = receipts.resolve_python_interpreter(str(script))
    assert interpreter == shutil.which("python3")
    assert version == _version_of(shutil.which("python3") or "")


def test_resolve_python_interpreter_reports_the_installed_pytest() -> None:
    pytest_bin = shutil.which("pytest")
    assert pytest_bin is not None
    interpreter, version = receipts.resolve_python_interpreter(pytest_bin)
    assert interpreter is not None
    assert version == _version_of(interpreter)
    assert version is not None

"""Fast unit tests for scripts/check_quality.py."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from scripts import check_quality


def _make_minimal_repo(root: Path) -> None:
    (root / "docs").mkdir(parents=True)
    (root / "data").mkdir(parents=True)
    for rel in check_quality.REQUIRED_FILES:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("placeholder\n", encoding="utf-8")
    (root / ".gitignore").write_text(
        ".worktrees/\n.sindexer/\n/build/\n/runtime/\n",
        encoding="utf-8",
    )
    os.symlink("AGENTS.md", root / "CLAUDE.md")


def test_minimal_repo_passes_structural_quality(tmp_path: Path) -> None:
    _make_minimal_repo(tmp_path)
    passed, checks, report_path = check_quality.run_quality(
        tmp_path, skip_ruff=True, skip_tests=True, write_report=True
    )
    assert passed is True
    assert all(c["passed"] for c in checks)
    assert report_path is not None
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["passed"] is True
    assert "does_not_prove" in payload["scope"]


def test_claude_symlink_must_be_relative_to_agents(tmp_path: Path) -> None:
    _make_minimal_repo(tmp_path)
    (tmp_path / "CLAUDE.md").unlink()
    (tmp_path / "CLAUDE.md").write_text("copy\n", encoding="utf-8")
    res = check_quality.check_claude_symlink(tmp_path)
    assert res["passed"] is False

    (tmp_path / "CLAUDE.md").unlink()
    os.symlink(str(tmp_path / "AGENTS.md"), tmp_path / "CLAUDE.md")
    res_abs = check_quality.check_claude_symlink(tmp_path)
    assert res_abs["passed"] is False


def test_forbidden_paths_reject_workflows_and_fossil_dirs(tmp_path: Path) -> None:
    _make_minimal_repo(tmp_path)
    (tmp_path / ".github" / "workflows").mkdir(parents=True)
    (tmp_path / "reports").mkdir()
    res = check_quality.check_forbidden_paths(tmp_path)
    assert res["passed"] is False
    assert ".github/workflows" in res["detail"]
    assert "reports/" in res["detail"]


def test_unlink_failure_writes_a_failure_receipt_instead_of_crashing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A receipt that cannot be cleared must not crash or leave a stale PASS."""
    _make_minimal_repo(tmp_path)
    stale = check_quality.receipts.receipt_path(tmp_path, "quality")
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_text('{"passed": true}\n', encoding="utf-8")

    def refuse(root: Path, mode: str) -> Path:
        raise OSError("cannot clear stale receipt")

    monkeypatch.setattr(check_quality.receipts, "unlink_stale_receipt", refuse)

    passed, checks, report_path = check_quality.run_quality(
        tmp_path, skip_ruff=True, skip_tests=True, write_report=True
    )

    assert passed is False
    assert report_path is not None
    assert any(c["name"] == "startup-error" for c in checks)
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["passed"] is False
    assert any(c["name"] == "startup-error" for c in payload["checks"])
    assert payload["scope"]["proves"] == []
    on_disk = json.loads(stale.read_text(encoding="utf-8"))
    assert on_disk["passed"] is False


def test_scope_reflects_the_checks_that_actually_ran() -> None:
    skipped = check_quality.build_quality_scope(skip_ruff=True, skip_tests=True)
    assert skipped["proves"] == [
        "Canonical Lapis repository layout, relative CLAUDE.md symlink, and .gitignore invariants",
        "Absence of GitHub Actions workflows and speculative fossil root directories",
    ]
    assert not any("unit test execution" in claim for claim in skipped["proves"])
    assert not any("Ruff lint" in claim for claim in skipped["proves"])
    assert any("tests skipped" in claim for claim in skipped["does_not_prove"])
    assert any("ruff" in claim.lower() for claim in skipped["does_not_prove"])

    ran = check_quality.build_quality_scope(skip_ruff=False, skip_tests=False)
    assert any("Fast offline unit test execution" in claim for claim in ran["proves"])
    assert any("Ruff lint" in claim for claim in ran["proves"])
    assert not any("skipped" in claim for claim in ran["proves"])


def test_aborted_scope_claims_nothing() -> None:
    aborted = check_quality.build_quality_scope(
        skip_ruff=False, skip_tests=False, aborted=True
    )
    assert aborted["proves"] == []
    assert any("did not complete" in claim for claim in aborted["does_not_prove"])


def test_receipt_scope_matches_the_run_that_produced_it(tmp_path: Path) -> None:
    _make_minimal_repo(tmp_path)
    _, _, report_path = check_quality.run_quality(
        tmp_path, skip_ruff=True, skip_tests=True, write_report=True
    )
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["scope"] == check_quality.build_quality_scope(
        skip_ruff=True, skip_tests=True
    )
    assert "Fast offline unit test execution" not in " ".join(
        payload["scope"]["proves"]
    )

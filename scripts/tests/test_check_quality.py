"""Fast unit tests for scripts/check_quality.py and scripts/receipts.py."""

from __future__ import annotations

import json
import os
from pathlib import Path

from scripts import check_quality, receipts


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


def test_unlink_stale_receipt_removes_prior_pass(tmp_path: Path) -> None:
    path = receipts.receipt_path(tmp_path, "quality")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{"passed": true}\n', encoding="utf-8")
    assert path.exists()
    receipts.unlink_stale_receipt(tmp_path, "quality")
    assert not path.exists()

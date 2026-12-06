"""Structured verification receipt helper for pantry checks.

Every check run unlinks its target receipt before starting so an interrupted
run cannot leave a stale PASS on disk, and writes a structured failure receipt
when startup or validation aborts.
"""

from __future__ import annotations

import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RECEIPT_SCHEMA_VERSION = 1


def git_revision_state(root: Path) -> tuple[str | None, bool]:
    """Return (HEAD commit hash or None, dirty flag) for root."""
    try:
        head_proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        revision = head_proc.stdout.strip() if head_proc.returncode == 0 else None
        status_proc = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        dirty = (
            bool(status_proc.stdout.strip()) if status_proc.returncode == 0 else True
        )
        return revision or None, dirty
    except (OSError, subprocess.SubprocessError):
        return None, True


def receipt_path(root: Path, mode: str) -> Path:
    """Return the canonical machine-generated receipt path for a check mode."""
    return root / "build" / "reports" / mode / "receipt.json"


def unlink_stale_receipt(root: Path, mode: str) -> Path:
    """Remove any prior receipt before a check starts."""
    path = receipt_path(root, mode)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        path.unlink()
    return path


def write_receipt(
    root: Path,
    mode: str,
    *,
    scope: dict[str, Any],
    checks: list[dict[str, Any]],
    passed: bool,
    extra: dict[str, Any] | None = None,
) -> Path:
    """Write a structured JSON receipt under build/reports/<mode>/receipt.json."""
    path = receipt_path(root, mode)
    path.parent.mkdir(parents=True, exist_ok=True)
    revision, dirty = git_revision_state(root)
    payload: dict[str, Any] = {
        "schema_version": RECEIPT_SCHEMA_VERSION,
        "mode": mode,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "source_revision": revision,
        "dirty": dirty,
        "scope": scope,
        "checks": checks,
        "passed": passed,
    }
    if extra:
        payload.update(extra)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path

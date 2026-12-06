"""Structured verification receipt helper for pantry checks.

Every check run unlinks its target receipt before starting so an interrupted
run cannot leave a stale PASS on disk, and writes a structured failure receipt
when startup or validation aborts.

`platform.python` names the interpreter that ran the checks the receipt
describes: the dispatcher's own interpreter for repository checks, and the
pytest executable's interpreter for a test tier. `platform.python_executable`
names that interpreter's path.
"""

from __future__ import annotations

import json
import os
import platform
import shlex
import shutil
import subprocess
import sys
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


def _interpreter_version(interpreter: str) -> str | None:
    """Return the Python version reported by interpreter, or None if unusable."""
    try:
        proc = subprocess.run(
            [interpreter, "-c", "import sys; print(sys.version.split()[0])"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip() or None


def resolve_python_interpreter(executable: str) -> tuple[str | None, str | None]:
    """Return (interpreter path, version) for the Python that runs executable.

    A console script such as `pytest` names its interpreter in a shebang, so the
    shebang is resolved first. A PATH `python3` is the fallback when the
    shebang is missing or does not name a usable Python interpreter.
    """
    candidates: list[str] = []
    try:
        head = Path(executable).read_text(encoding="utf-8", errors="replace")
        first_line = head.splitlines()[:1]
    except OSError:
        first_line = []
    if first_line and first_line[0].startswith("#!"):
        tokens = shlex.split(first_line[0][2:].strip())
        if tokens:
            if os.path.basename(tokens[0]) == "env":
                names = [t for t in tokens[1:] if not t.startswith("-")]
                if names:
                    resolved = shutil.which(names[0])
                    if resolved:
                        candidates.append(resolved)
            else:
                candidates.append(tokens[0])
    fallback = shutil.which("python3")
    if fallback:
        candidates.append(fallback)

    for interpreter in candidates:
        version = _interpreter_version(interpreter)
        if version:
            return interpreter, version
    return (candidates[0] if candidates else None), None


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
    python_version: str | None = None,
    python_executable: str | None = None,
) -> Path:
    """Write a structured JSON receipt under build/reports/<mode>/receipt.json.

    `python_version` and `python_executable` name the interpreter that ran the
    recorded checks; they default to the interpreter running this process.
    """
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
            "python": python_version or platform.python_version(),
            "python_executable": python_executable or sys.executable,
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

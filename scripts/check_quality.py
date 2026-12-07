"""Repository hygiene and code quality checker for pantry."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

if __package__:
    from . import receipts
else:
    import receipts

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = (
    "AGENTS.md",
    "README.md",
    "CONTRIBUTING.md",
    "LICENSE",
    "CHANGELOG.md",
    "SECURITY.md",
    "CODE_OF_CONDUCT.md",
    "docs/architecture.md",
    "docs/status.md",
    "justfile",
    ".gitignore",
    "ruff.toml",
    "pyproject.toml",
    "data/pantry.json",
)

REQUIRED_GITIGNORE_TOKENS = (
    ".worktrees/",
    ".sindexer/",
    "/build/",
    "/runtime/",
)

FORBIDDEN_ROOT_DIRS = (
    "reports",
    "tasks",
    "archives",
    "logs",
    "agent_workspace",
)


def build_quality_scope(
    *, skip_ruff: bool, skip_tests: bool, aborted: bool = False
) -> dict[str, list[str]]:
    """Build the receipt scope from the checks that actually ran.

    A skipped check is never claimed as proved, and an aborted run claims
    nothing at all.
    """
    if aborted:
        return {
            "proves": [],
            "does_not_prove": [
                "Quality checks did not complete; see the startup-error check for the cause",
                "Culinary taste, emulsion stability on a live stove, or real kitchen stock accuracy",
            ],
        }

    proves = [
        "Canonical Lapis repository layout, relative CLAUDE.md symlink, and .gitignore invariants",
        "Absence of GitHub Actions workflows and speculative fossil root directories",
    ]
    does_not_prove = [
        "Culinary taste, emulsion stability on a live stove, or real kitchen stock accuracy",
        "Complete subprocess/end-to-end tests (run `just test-complete` separately)",
    ]
    if skip_ruff:
        does_not_prove.append(
            "Ruff lint and format compliance (ruff checks skipped for this run)"
        )
    else:
        proves.append("Ruff lint and format compliance across scripts/")
    if skip_tests:
        does_not_prove.append(
            "Fast offline unit test execution (tests skipped for this run)"
        )
    else:
        proves.append("Fast offline unit test execution")
    return {"proves": proves, "does_not_prove": does_not_prove}


def check_claude_symlink(root: Path) -> dict[str, Any]:
    """Verify CLAUDE.md is a relative symlink pointing to AGENTS.md."""
    claude = root / "CLAUDE.md"
    agents = root / "AGENTS.md"
    if not agents.is_file():
        return {
            "name": "claude-symlink",
            "passed": False,
            "detail": "AGENTS.md missing",
        }
    if not claude.is_symlink():
        return {
            "name": "claude-symlink",
            "passed": False,
            "detail": "CLAUDE.md must be a relative symlink to AGENTS.md",
        }
    target = os.readlink(claude)
    if target != "AGENTS.md":
        return {
            "name": "claude-symlink",
            "passed": False,
            "detail": f"CLAUDE.md links to {target!r}, expected 'AGENTS.md'",
        }
    return {
        "name": "claude-symlink",
        "passed": True,
        "detail": "CLAUDE.md -> AGENTS.md",
    }


def check_required_files(root: Path) -> dict[str, Any]:
    """Verify required canonical files exist."""
    missing = [rel for rel in REQUIRED_FILES if not (root / rel).is_file()]
    if missing:
        return {
            "name": "required-files",
            "passed": False,
            "detail": f"Missing required files: {', '.join(missing)}",
        }
    return {
        "name": "required-files",
        "passed": True,
        "detail": f"{len(REQUIRED_FILES)} canonical files present",
    }


def check_gitignore(root: Path) -> dict[str, Any]:
    """Verify ignored machine-state paths are present in root .gitignore."""
    gitignore = root / ".gitignore"
    if not gitignore.is_file():
        return {"name": "gitignore", "passed": False, "detail": ".gitignore missing"}
    lines = {
        line.strip() for line in gitignore.read_text(encoding="utf-8").splitlines()
    }
    missing = [
        token
        for token in REQUIRED_GITIGNORE_TOKENS
        if token not in lines
        and token.lstrip("/") not in lines
        and f"/{token}" not in lines
    ]
    if missing:
        return {
            "name": "gitignore",
            "passed": False,
            "detail": f".gitignore missing entries: {', '.join(missing)}",
        }
    return {
        "name": "gitignore",
        "passed": True,
        "detail": "required ignore rules present",
    }


def check_forbidden_paths(root: Path) -> dict[str, Any]:
    """Verify no GitHub Actions workflows or speculative fossil root directories exist."""
    violations: list[str] = []
    workflows = root / ".github" / "workflows"
    if workflows.exists():
        violations.append(".github/workflows")
    for dirname in FORBIDDEN_ROOT_DIRS:
        if (root / dirname).exists():
            violations.append(f"{dirname}/")
    if violations:
        return {
            "name": "forbidden-paths",
            "passed": False,
            "detail": f"Forbidden paths present: {', '.join(violations)}",
        }
    return {
        "name": "forbidden-paths",
        "passed": True,
        "detail": "no .github/workflows or fossil root directories",
    }


def _run_tool(name: str, command: list[str], cwd: Path) -> dict[str, Any]:
    """Run an external CLI check and capture pass/fail without leaking host secrets."""
    proc = subprocess.run(
        command,
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    output = (proc.stdout + "\n" + proc.stderr).strip()
    detail_lines = [line for line in output.splitlines() if line.strip()]
    summary = detail_lines[-1] if detail_lines else f"exit {proc.returncode}"
    return {
        "name": name,
        "command": command,
        "returncode": proc.returncode,
        "passed": proc.returncode == 0,
        "detail": summary if proc.returncode == 0 else output[:1200],
    }


def run_quality(
    root: Path = ROOT,
    *,
    skip_ruff: bool = False,
    skip_tests: bool = False,
    write_report: bool = True,
) -> tuple[bool, list[dict[str, Any]], Path | None]:
    """Execute quality checks and write build/reports/quality/receipt.json."""
    checks: list[dict[str, Any]] = []
    aborted = False
    passed = False
    try:
        if write_report:
            receipts.unlink_stale_receipt(root, "quality")
        checks.append(check_claude_symlink(root))
        checks.append(check_required_files(root))
        checks.append(check_gitignore(root))
        checks.append(check_forbidden_paths(root))

        if not skip_ruff:
            ruff_bin = shutil.which("ruff")
            if not ruff_bin:
                checks.append(
                    {
                        "name": "ruff-check",
                        "passed": False,
                        "detail": "ruff not found on PATH",
                    }
                )
            else:
                checks.append(
                    _run_tool(
                        "ruff-check",
                        [ruff_bin, "check", "--config", "ruff.toml", "scripts"],
                        root,
                    )
                )
                checks.append(
                    _run_tool(
                        "ruff-format-check",
                        [
                            ruff_bin,
                            "format",
                            "--check",
                            "--config",
                            "ruff.toml",
                            "scripts",
                        ],
                        root,
                    )
                )

        if not skip_tests:
            pytest_bin = shutil.which("pytest")
            if not pytest_bin:
                checks.append(
                    {
                        "name": "pytest-fast",
                        "passed": False,
                        "detail": "pytest not found on PATH",
                    }
                )
            else:
                pytest_check = _run_tool(
                    "pytest-fast",
                    [pytest_bin, "-q", "-m", "not complete"],
                    root,
                )
                interpreter, interpreter_version = receipts.resolve_python_interpreter(
                    pytest_bin
                )
                if interpreter_version:
                    pytest_check["python"] = interpreter_version
                    pytest_check["python_executable"] = interpreter
                checks.append(pytest_check)

        passed = all(item["passed"] for item in checks)
    except Exception as exc:
        aborted = True
        checks.append(
            {
                "name": "startup-error",
                "passed": False,
                "detail": f"{type(exc).__name__}: {exc}",
            }
        )
        passed = False

    report_path: Path | None = None
    if write_report:
        try:
            report_path = receipts.write_receipt(
                root,
                "quality",
                scope=build_quality_scope(
                    skip_ruff=skip_ruff, skip_tests=skip_tests, aborted=aborted
                ),
                checks=checks,
                passed=passed,
            )
        except Exception as exc:
            checks.append(
                {
                    "name": "receipt-write-error",
                    "passed": False,
                    "detail": f"{type(exc).__name__}: {exc}",
                }
            )
            passed = False
    return passed, checks, report_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run pantry repository quality checks."
    )
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--skip-ruff", action="store_true")
    parser.add_argument("--skip-tests", action="store_true")
    args = parser.parse_args(argv)

    passed, checks, report_path = run_quality(
        args.root.resolve(),
        skip_ruff=args.skip_ruff,
        skip_tests=args.skip_tests,
    )
    for item in checks:
        mark = "PASS" if item["passed"] else "FAIL"
        print(f"[{mark}] {item['name']}: {item['detail']}")
    if report_path is not None:
        print(f"Receipt: {report_path}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

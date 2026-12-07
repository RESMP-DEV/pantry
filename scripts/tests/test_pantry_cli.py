"""Fast and complete subprocess tests for scripts/pantry.py and justfile."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import check_pantry, pantry, receipts

ROOT = Path(__file__).resolve().parents[2]

BROKEN_RECIPE = """+++
slug = "broken-probe"
title = "Broken probe recipe"
status = "proposed"
sauce_weight = "medium"
servings = 4
anchor_ingredient = "nonexistent_item"
ingredients = [
  { id = "nonexistent_item", amount = 1, unit = "oz" },
]
exclusions = []
+++

## Cook

Warm the nonexistent item slowly until it softens and the sauce comes together.

## Reference quantities

- 1 oz nonexistent item
"""


def _copy_repo_fixture(root: Path) -> Path:
    """Copy the pantry data and recipes into a scratch root."""
    shutil.copytree(ROOT / "data", root / "data")
    shutil.copytree(ROOT / "recipes", root / "recipes")
    return root


def _copy_starter_assets(root: Path) -> None:
    """Copy only the starter assets, so a scratch root looks like a fresh fork."""
    (root / "data").mkdir(parents=True, exist_ok=True)
    for name in ("pantry.starter.json", "recipe_template.md"):
        shutil.copyfile(ROOT / "data" / name, root / "data" / name)


def _copy_repo_tree(dest: Path) -> Path:
    """Copy the whole repository into dest so a run cannot touch real receipts."""
    shutil.copytree(
        ROOT,
        dest,
        ignore=shutil.ignore_patterns(
            ".git",
            "build",
            ".worktrees",
            "__pycache__",
            ".pytest_cache",
            ".ruff_cache",
        ),
        symlinks=True,
    )
    return dest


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


def _alternate_python() -> str:
    """Return a Python interpreter whose version differs from the running one."""
    running = platform.python_version()
    for candidate in (
        "/usr/bin/python3",
        shutil.which("python3.9"),
        shutil.which("python3.10"),
        shutil.which("python3.11"),
        shutil.which("python3.13"),
        shutil.which("python3.14"),
        shutil.which("python3.15"),
    ):
        if not candidate or not Path(candidate).exists():
            continue
        version = _version_of(candidate)
        if version and version != running:
            return candidate
    return sys.executable


def _assert_single_error_line(err: str) -> None:
    """Assert stderr carries one error line and no traceback."""
    assert "Traceback" not in err
    lines = [line for line in err.strip().splitlines() if line.strip()]
    assert len(lines) == 1
    assert lines[0].startswith("Error:")


def test_format_qty_clean_output() -> None:
    assert pantry._format_qty(2.0) == "2"
    assert pantry._format_qty(1.5) == "1.5"
    assert pantry._format_qty(0.25) == "0.25"


@pytest.mark.complete
def test_cli_check_and_quality_subprocesses_write_receipts(tmp_path: Path) -> None:
    # The subprocesses must run against a throwaway copy: running them in the
    # real root would overwrite build/reports/ with a test-generated receipt.
    repo = _copy_repo_tree(tmp_path / "repo")

    check_proc = subprocess.run(
        [sys.executable, "scripts/pantry.py", "check"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert check_proc.returncode == 0, check_proc.stdout + check_proc.stderr
    check_receipt = repo / "build" / "reports" / "pantry-check" / "receipt.json"
    assert check_receipt.is_file()
    payload = json.loads(check_receipt.read_text(encoding="utf-8"))
    assert payload["passed"] is True
    assert payload["recipes"][0]["slug"] == "cremini-yolk-glaze-pasta"

    qual_proc = subprocess.run(
        [sys.executable, "scripts/pantry.py", "quality", "--skip-tests"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert qual_proc.returncode == 0, qual_proc.stdout + qual_proc.stderr
    qual_receipt = repo / "build" / "reports" / "quality" / "receipt.json"
    assert qual_receipt.is_file()
    q_payload = json.loads(qual_receipt.read_text(encoding="utf-8"))
    assert q_payload["passed"] is True


@pytest.mark.complete
def test_cli_inventory_recipes_and_scaled_show() -> None:
    inv = subprocess.run(
        [
            sys.executable,
            "scripts/pantry.py",
            "inventory",
            "--status",
            "confirmed_on_hand",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert inv.returncode == 0
    assert "cremini_mushrooms" in inv.stdout
    assert "costco_pesto" in inv.stdout
    assert "heavy_cream" not in inv.stdout

    rec = subprocess.run(
        [sys.executable, "scripts/pantry.py", "recipes"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert rec.returncode == 0
    # The status is read from the recipe rather than hard-coded, so this test
    # keeps holding when a revision legitimately moves a recipe back to proposed.
    live_meta, _ = check_pantry.parse_recipe_file(
        ROOT / "recipes" / "cremini-yolk-glaze-pasta.md"
    )
    assert f"cremini-yolk-glaze-pasta [{live_meta['status']}]" in rec.stdout
    assert "costco_pesto" in rec.stdout
    assert "-> VALID" in rec.stdout

    show = subprocess.run(
        [
            sys.executable,
            "scripts/pantry.py",
            "show",
            "cremini-yolk-glaze-pasta",
            "--anchor",
            "12",
            "--variant",
            "angel-hair-reverse-order",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert show.returncode == 0
    assert "scale x1.5" in show.stdout
    assert "12 oz Angel hair pasta" in show.stdout
    assert "12 oz Cremini mushrooms" in show.stdout
    assert "0.75 cup Pecorino Romano" in show.stdout
    assert show.stdout.index("## Cook") < show.stdout.index("## Reference quantities")


@pytest.mark.complete
def test_justfile_dispatcher_entry_points() -> None:
    just_bin = shutil.which("just")
    assert just_bin is not None, "just must be installed in the baseline toolchain"
    proc = subprocess.run(
        [just_bin, "pantry-check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "[PASS] pantry-schema" in proc.stdout


def test_show_rejects_non_positive_servings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_repo_fixture(tmp_path)
    rc = pantry.cmd_show(
        tmp_path, "cremini-yolk-glaze-pasta", servings=0, anchor=None, variant=None
    )
    assert rc == 1
    err = capsys.readouterr().err
    _assert_single_error_line(err)
    assert "servings" in err


def test_show_rejects_servings_together_with_anchor(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_repo_fixture(tmp_path)
    rc = pantry.cmd_show(
        tmp_path, "cremini-yolk-glaze-pasta", servings=4, anchor=12, variant=None
    )
    assert rc == 1
    err = capsys.readouterr().err
    _assert_single_error_line(err)
    assert "at most one" in err


def test_show_rejects_unknown_variant(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_repo_fixture(tmp_path)
    rc = pantry.cmd_show(
        tmp_path, "cremini-yolk-glaze-pasta", servings=None, anchor=None, variant="nope"
    )
    assert rc == 1
    err = capsys.readouterr().err
    _assert_single_error_line(err)
    assert "unknown variant" in err


def test_inventory_reports_corrupt_pantry_json_as_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_repo_fixture(tmp_path)
    (tmp_path / "data" / "pantry.json").write_text("{ not json", encoding="utf-8")
    rc = pantry.cmd_inventory(tmp_path, None)
    assert rc == 1
    err = capsys.readouterr().err
    _assert_single_error_line(err)
    assert "data/pantry.json" in err


def test_recipes_reports_corrupt_pantry_json_as_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_repo_fixture(tmp_path)
    (tmp_path / "data" / "pantry.json").write_text("{ not json", encoding="utf-8")
    rc = pantry.cmd_recipes(tmp_path)
    assert rc == 1
    err = capsys.readouterr().err
    _assert_single_error_line(err)
    assert "data/pantry.json" in err


def test_show_reports_corrupt_pantry_json_as_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_repo_fixture(tmp_path)
    (tmp_path / "data" / "pantry.json").write_text("{ not json", encoding="utf-8")
    rc = pantry.cmd_show(
        tmp_path, "cremini-yolk-glaze-pasta", servings=None, anchor=None, variant=None
    )
    assert rc == 1
    err = capsys.readouterr().err
    _assert_single_error_line(err)
    assert "data/pantry.json" in err


def test_cmd_recipes_returns_nonzero_when_a_recipe_is_invalid(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_repo_fixture(tmp_path)
    (tmp_path / "recipes" / "broken-probe.md").write_text(
        BROKEN_RECIPE, encoding="utf-8"
    )
    rc = pantry.cmd_recipes(tmp_path)
    out = capsys.readouterr().out
    assert rc == 1
    assert "broken-probe" in out
    assert "INVALID" in out


def test_cmd_recipes_returns_zero_when_every_recipe_is_valid(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_repo_fixture(tmp_path)
    rc = pantry.cmd_recipes(tmp_path)
    out = capsys.readouterr().out
    assert rc == 0
    assert "-> VALID" in out


def test_test_tier_receipt_records_the_pytest_interpreter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The receipt must name the interpreter that ran pytest, not the dispatcher."""
    interpreter = _alternate_python()
    expected_version = _version_of(interpreter)
    assert expected_version is not None
    fake_pytest = tmp_path / "fake-pytest"
    fake_pytest.write_text(
        f"#!{interpreter}\nimport sys\nsys.exit(0)\n", encoding="utf-8"
    )
    fake_pytest.chmod(0o755)

    class _ShutilStub:
        @staticmethod
        def which(name: str) -> str | None:
            if name == "pytest":
                return str(fake_pytest)
            return shutil.which(name)

    monkeypatch.setattr(pantry, "shutil", _ShutilStub)

    rc = pantry._run_pytest_tier(tmp_path, "test-fast", "not complete")
    assert rc == 0
    payload = json.loads(
        (tmp_path / "build" / "reports" / "test-fast" / "receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert payload["platform"]["python"] == expected_version
    assert payload["platform"]["python_executable"] == interpreter
    assert payload["checks"][0]["python"] == expected_version
    if expected_version != platform.python_version():
        assert payload["platform"]["python"] != platform.python_version()


@pytest.mark.complete
def test_test_fast_receipt_names_the_pytest_interpreter_not_the_dispatcher() -> None:
    dispatcher = shutil.which("python3")
    pytest_bin = shutil.which("pytest")
    assert dispatcher is not None and pytest_bin is not None
    interpreter, version = receipts.resolve_python_interpreter(pytest_bin)
    assert version is not None
    dispatcher_version = _version_of(dispatcher)

    proc = subprocess.run(
        [dispatcher, "scripts/pantry.py", "test-fast"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    payload = json.loads(
        (ROOT / "build" / "reports" / "test-fast" / "receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert payload["platform"]["python"] == version
    assert payload["platform"]["python_executable"] == interpreter
    if dispatcher_version != version:
        assert payload["platform"]["python"] != dispatcher_version


@pytest.mark.complete
def test_just_recipes_exits_nonzero_when_a_recipe_is_invalid(tmp_path: Path) -> None:
    just_bin = shutil.which("just")
    assert just_bin is not None, "just must be installed in the baseline toolchain"
    repo = tmp_path / "repo"
    shutil.copytree(
        ROOT,
        repo,
        ignore=shutil.ignore_patterns(
            ".git", "build", ".worktrees", "__pycache__", ".pytest_cache"
        ),
        symlinks=True,
    )
    (repo / "recipes" / "broken-probe.md").write_text(BROKEN_RECIPE, encoding="utf-8")
    proc = subprocess.run(
        [just_bin, "recipes"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode != 0
    assert "INVALID" in proc.stdout


def test_starter_pantry_is_valid() -> None:
    """A fork's first `just init` must produce a pantry the checker accepts."""
    payload = json.loads(
        (ROOT / "data" / "pantry.starter.json").read_text(encoding="utf-8")
    )
    errors, items_by_id = check_pantry.validate_pantry_data(payload)
    assert errors == []
    assert len(items_by_id) == 10


def test_init_writes_a_valid_starter_pantry(tmp_path: Path) -> None:
    _copy_starter_assets(tmp_path)
    assert pantry.cmd_init(tmp_path, force=False) == 0
    target = tmp_path / "data" / "pantry.json"
    assert target.is_file()
    errors, _ = check_pantry.validate_pantry_data(
        json.loads(target.read_text(encoding="utf-8"))
    )
    assert errors == []


def test_init_refuses_to_overwrite_without_force(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_starter_assets(tmp_path)
    target = tmp_path / "data" / "pantry.json"
    target.write_text('{"schema_version": 1, "items": []}\n', encoding="utf-8")
    assert pantry.cmd_init(tmp_path, force=False) == 1
    _assert_single_error_line(capsys.readouterr().err)
    assert target.read_text(encoding="utf-8") == '{"schema_version": 1, "items": []}\n'


def test_init_force_replaces_an_existing_pantry(tmp_path: Path) -> None:
    _copy_starter_assets(tmp_path)
    target = tmp_path / "data" / "pantry.json"
    target.write_text("stale\n", encoding="utf-8")
    assert pantry.cmd_init(tmp_path, force=True) == 0
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    assert len(payload["items"]) == 10


def test_new_recipe_scaffold_validates_against_the_starter_pantry(
    tmp_path: Path,
) -> None:
    """The whole point of the scaffold: init plus new-recipe must pass the checker."""
    _copy_starter_assets(tmp_path)
    (tmp_path / "recipes").mkdir()
    assert pantry.cmd_init(tmp_path, force=False) == 0
    assert pantry.cmd_new_recipe(tmp_path, "tuesday-pasta", title="Tuesday Pasta") == 0
    passed, checks, _ = check_pantry.run_pantry_check(tmp_path, write_report=False)
    assert passed is True, checks
    text = (tmp_path / "recipes" / "tuesday-pasta.md").read_text(encoding="utf-8")
    assert 'slug = "tuesday-pasta"' in text
    assert 'title = "Tuesday Pasta"' in text


def test_new_recipe_rejects_a_non_kebab_slug(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_starter_assets(tmp_path)
    assert pantry.cmd_new_recipe(tmp_path, "Bad Slug", title=None) == 1
    _assert_single_error_line(capsys.readouterr().err)
    assert not (tmp_path / "recipes" / "Bad Slug.md").exists()


def test_new_recipe_refuses_to_overwrite(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_starter_assets(tmp_path)
    (tmp_path / "recipes").mkdir()
    (tmp_path / "recipes" / "dupe.md").write_text("existing\n", encoding="utf-8")
    assert pantry.cmd_new_recipe(tmp_path, "dupe", title=None) == 1
    _assert_single_error_line(capsys.readouterr().err)
    assert (tmp_path / "recipes" / "dupe.md").read_text(
        encoding="utf-8"
    ) == "existing\n"


@pytest.mark.complete
def test_just_new_recipe_forwards_a_multi_word_title(tmp_path: Path) -> None:
    """`just` re-splits variadic args, so the title must be bound as one parameter."""
    just_bin = shutil.which("just")
    assert just_bin is not None, "just must be installed in the baseline toolchain"
    repo = tmp_path / "repo"
    shutil.copytree(
        ROOT,
        repo,
        ignore=shutil.ignore_patterns(
            ".git", "build", ".worktrees", "__pycache__", ".pytest_cache", ".ruff_cache"
        ),
        symlinks=True,
    )
    (repo / "recipes").mkdir(exist_ok=True)
    proc = subprocess.run(
        [just_bin, "new-recipe", "test-dish", "Test Dish"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    text = (repo / "recipes" / "test-dish.md").read_text(encoding="utf-8")
    assert 'title = "Test Dish"' in text


def test_version_flag_prints_the_release_version() -> None:
    """A release tag and the code must not drift apart silently."""
    proc = subprocess.run(
        [sys.executable, "scripts/pantry.py", "--version"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.strip() == f"pantry {pantry.__version__}"


def test_show_uses_the_swapped_ingredient_note(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """A variant swap must not print the base ingredient's note under the new name."""
    _copy_repo_fixture(tmp_path)
    assert (
        pantry.cmd_show(
            tmp_path,
            "cremini-yolk-glaze-pasta",
            servings=None,
            anchor=None,
            variant="angel-hair-reverse-order",
        )
        == 0
    )
    out = capsys.readouterr().out
    assert "Angel hair pasta" in out
    note_line = out.split("Angel hair pasta", 1)[1].splitlines()[1]
    assert "orecchiette" not in note_line, note_line
    assert "Delicate thin strands" in note_line, note_line


def test_use_soon_orders_perishables_oldest_first_and_matches_recipes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_repo_fixture(tmp_path)
    pantry_path = tmp_path / "data" / "pantry.json"
    payload = json.loads(pantry_path.read_text(encoding="utf-8"))
    for item in payload["items"]:
        if item["id"] == "cremini_mushrooms":
            item["purchased_at"] = "2026-12-05"
            item["perishability"] = "quick"
            item["quantity_note"] = "24 oz pack"
        elif item["id"] == "garlic":
            item["purchased_at"] = "2026-12-01"
            item["perishability"] = "moderate"
    payload["items"].append(
        {
            "id": "boneless_lamb_leg",
            "name": "Boneless lamb leg roast (portioned)",
            "category": "proteins",
            "status": "confirmed_on_hand",
            "default_unit": "lb",
            "purchased_at": "2026-12-06",
            "perishability": "freezer",
            "quantity_note": "3 x 2 lb bags",
        }
    )
    pantry_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    assert pantry.cmd_use_soon(tmp_path, as_of="2026-12-07", as_json=True) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["as_of"] == "2026-12-07"
    assert data["quick"][0]["id"] == "cremini_mushrooms"
    assert data["quick"][0]["age_days"] == 2
    assert data["moderate"][0]["id"] == "garlic"
    assert data["moderate"][0]["age_days"] == 6
    assert data["freezer"][0]["id"] == "boneless_lamb_leg"
    assert "cremini_mushrooms" in data["ready_recipes"][0]["matching_use_soon"]

    assert pantry.cmd_use_soon(tmp_path, as_of="2026-12-07", as_json=False) == 0
    text = capsys.readouterr().out
    assert "Use first — quick perishables" in text
    assert "bought 2026-12-05, 2d ago | 24 oz pack" in text
    assert "Freezer stash" in text
    assert "without needing a meat centerpiece" in text


def test_use_soon_rejects_invalid_as_of_as_single_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _copy_repo_fixture(tmp_path)
    rc = pantry.cmd_use_soon(tmp_path, as_of="2026-13-40", as_json=False)
    assert rc == 1
    err = capsys.readouterr().err
    _assert_single_error_line(err)
    assert "--as-of" in err


@pytest.mark.complete
def test_just_use_soon_runs_cleanly() -> None:
    just_bin = shutil.which("just")
    assert just_bin is not None, "just must be installed in the baseline toolchain"
    proc = subprocess.run(
        [just_bin, "use-soon", "--as-of", "2026-12-07"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "Use-soon check (as of 2026-12-07; pull-based):" in proc.stdout
    assert "cremini_mushrooms" in proc.stdout

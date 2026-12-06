"""Fast and complete subprocess tests for scripts/pantry.py and justfile."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import pantry

ROOT = Path(__file__).resolve().parents[2]


def test_format_qty_clean_output() -> None:
    assert pantry._format_qty(2.0) == "2"
    assert pantry._format_qty(1.5) == "1.5"
    assert pantry._format_qty(0.25) == "0.25"


@pytest.mark.complete
def test_cli_check_and_quality_subprocesses_write_receipts() -> None:
    check_proc = subprocess.run(
        [sys.executable, "scripts/pantry.py", "check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert check_proc.returncode == 0, check_proc.stdout + check_proc.stderr
    check_receipt = ROOT / "build" / "reports" / "pantry-check" / "receipt.json"
    assert check_receipt.is_file()
    payload = json.loads(check_receipt.read_text(encoding="utf-8"))
    assert payload["passed"] is True
    assert payload["recipes"][0]["slug"] == "cremini-yolk-glaze-pasta"

    qual_proc = subprocess.run(
        [sys.executable, "scripts/pantry.py", "quality", "--skip-tests"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert qual_proc.returncode == 0, qual_proc.stdout + qual_proc.stderr
    qual_receipt = ROOT / "build" / "reports" / "quality" / "receipt.json"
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
    assert "cremini-yolk-glaze-pasta [cooked]" in rec.stdout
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
    assert "0.75 cup Parmigiano-Reggiano" in show.stdout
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

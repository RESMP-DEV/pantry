"""Fast unit tests for scripts/check_pantry.py."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scripts import check_pantry


def _sample_pantry() -> dict:
    return {
        "schema_version": 1,
        "updated_at": "2026-12-05",
        "items": [
            {
                "id": "cremini_mushrooms",
                "name": "Cremini mushrooms",
                "category": "produce",
                "status": "confirmed_on_hand",
                "default_unit": "g",
            },
            {
                "id": "small_pasta",
                "name": "Small pasta",
                "category": "pasta",
                "status": "confirmed_on_hand",
                "default_unit": "g",
            },
            {
                "id": "angel_hair_pasta",
                "name": "Angel hair",
                "category": "pasta",
                "status": "confirmed_on_hand",
                "default_unit": "g",
            },
            {
                "id": "heavy_cream",
                "name": "Heavy cream",
                "category": "dairy_eggs",
                "status": "explicitly_absent",
                "default_unit": "ml",
            },
        ],
    }


def _write_recipe(
    path: Path,
    frontmatter: str,
    body: str = (
        "## Cook\n\n"
        "Cook the pasta until 2 minutes before al dente, sear the mushrooms dry, "
        "and finish off-burner.\n\n"
        "## Reference quantities\n\n"
        "- Small pasta: 8 oz\n"
    ),
) -> None:
    path.write_text(f"+++\n{frontmatter.strip()}\n+++\n\n{body}", encoding="utf-8")


def test_live_repo_pantry_and_recipes_pass() -> None:
    passed, checks, _ = check_pantry.run_pantry_check(
        check_pantry.ROOT, write_report=False
    )
    assert passed is True
    assert any(c["name"] == "recipe:cremini-yolk-glaze-pasta" for c in checks)


def test_exclusion_and_absent_ingredient_rejected(tmp_path: Path) -> None:
    errors, items_by_id = check_pantry.validate_pantry_data(_sample_pantry())
    assert errors == []

    rpath = tmp_path / "bad-pasta.md"
    _write_recipe(
        rpath,
        """
slug = "bad-pasta"
title = "Bad Pasta"
status = "proposed"
servings = 2
anchor_ingredient = "small_pasta"
sauce_weight = "light"
exclusions = ["heavy_cream"]

[[ingredients]]
id = "small_pasta"
amount = 200
unit = "g"

[[ingredients]]
id = "heavy_cream"
amount = 100
unit = "ml"
""",
    )
    r_errors, summary = check_pantry.validate_recipe(rpath, items_by_id)
    assert summary["passed"] is False
    assert any("listed in exclusions" in e for e in r_errors)
    assert any("explicitly_absent" in e for e in r_errors)


def test_unknown_ingredient_and_slug_mismatch_rejected(tmp_path: Path) -> None:
    _, items_by_id = check_pantry.validate_pantry_data(_sample_pantry())
    rpath = tmp_path / "wrong-name.md"
    _write_recipe(
        rpath,
        """
slug = "other-slug"
title = "Mismatch"
status = "proposed"
servings = 2
anchor_ingredient = "small_pasta"
sauce_weight = "light"

[[ingredients]]
id = "small_pasta"
amount = 200
unit = "g"

[[ingredients]]
id = "truffle_butter"
amount = 10
unit = "g"
""",
    )
    r_errors, _ = check_pantry.validate_recipe(rpath, items_by_id)
    assert any("does not match" in e for e in r_errors)
    assert any("truffle_butter" in e for e in r_errors)


def test_scale_ingredients_by_servings_anchor_and_variant() -> None:
    rpath = check_pantry.ROOT / "recipes" / "cremini-yolk-glaze-pasta.md"
    meta, _ = check_pantry.parse_recipe_file(rpath)

    factor, scaled = check_pantry.scale_ingredients(meta, servings=4)
    assert factor == pytest.approx(2.0)
    by_id = {row["id"]: row for row in scaled}
    assert by_id["small_pasta"]["scaled_amount"] == pytest.approx(16.0)
    assert by_id["cremini_mushrooms"]["scaled_amount"] == pytest.approx(16.0)
    assert by_id["eggs"]["scaled_amount"] == pytest.approx(4.0)
    assert by_id["parmigiano_reggiano"]["scaled_amount"] == pytest.approx(1.0)

    factor2, scaled2 = check_pantry.scale_ingredients(
        meta, anchor_amount=4, variant_slug="angel-hair-reverse-order"
    )
    assert factor2 == pytest.approx(0.5)
    by_id2 = {row["id"]: row for row in scaled2}
    assert "angel_hair_pasta" in by_id2
    assert by_id2["angel_hair_pasta"]["scaled_amount"] == pytest.approx(4.0)
    assert by_id2["eggs"]["scaled_amount"] == pytest.approx(1.0)


def test_flow_notation_rejects_inline_quantities_and_fragmented_cook(
    tmp_path: Path,
) -> None:
    _, items_by_id = check_pantry.validate_pantry_data(_sample_pantry())
    rpath = tmp_path / "noisy-cook.md"
    _write_recipe(
        rpath,
        """
slug = "noisy-cook"
title = "Noisy Cook"
status = "proposed"
servings = 2
anchor_ingredient = "small_pasta"
sauce_weight = "light"

[[ingredients]]
id = "small_pasta"
amount = 8
unit = "oz"
""",
        body=(
            "## Cook\n\n"
            "### Step 1\n"
            "- Boil 8 oz pasta and add 2 cloves garlic.\n\n"
            "## Reference quantities\n\n"
            "- Small pasta: 8 oz\n"
        ),
    )
    r_errors, summary = check_pantry.validate_recipe(rpath, items_by_id)
    assert summary["passed"] is False
    assert any("cohesive prose block" in e for e in r_errors)
    assert any("omit inline ingredient quantities" in e for e in r_errors)


def test_startup_failure_still_writes_failure_receipt(tmp_path: Path) -> None:
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "pantry.json").write_text("{not valid json", encoding="utf-8")
    passed, checks, report_path = check_pantry.run_pantry_check(tmp_path)
    assert passed is False
    assert any(c["name"] == "startup-error" for c in checks)
    assert report_path is not None
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["passed"] is False

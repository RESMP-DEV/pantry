"""Fast unit tests for scripts/check_pantry.py."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import check_pantry

CHECK_SCRIPT = check_pantry.ROOT / "scripts" / "check_pantry.py"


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


def _live_items() -> dict[str, dict]:
    _, items_by_id = check_pantry.validate_pantry_data(
        check_pantry.load_pantry(check_pantry.ROOT)
    )
    return items_by_id


def _write_recipe(
    path: Path,
    frontmatter: str,
    body: str = (
        "## Cook\n\n"
        "Cook the pasta until 2 minutes before al dente, sear the mushrooms dry, "
        "and finish off-burner.\n\n"
        "Toss the pasta with the sauce and plate it.\n\n"
        "## Reference quantities\n\n"
        "- Small pasta: 8 oz\n"
    ),
) -> None:
    path.write_text(f"+++\n{frontmatter.strip()}\n+++\n\n{body}", encoding="utf-8")


def _write_probe_repo(
    root: Path,
    cook: str,
    *,
    frontmatter_extra: str = "",
    ingredients_extra: str = "",
) -> Path:
    """Build a single-recipe probe repository under root."""
    (root / "data").mkdir(parents=True, exist_ok=True)
    (root / "recipes").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(
        check_pantry.ROOT / "data" / "pantry.json", root / "data" / "pantry.json"
    )
    frontmatter = (
        "+++\n"
        'slug = "probe-recipe"\n'
        'title = "Probe Recipe"\n'
        'status = "proposed"\n'
        "servings = 2\n"
        'anchor_ingredient = "small_pasta"\n'
        'sauce_weight = "light"\n'
        f"{frontmatter_extra}\n"
        "[[ingredients]]\n"
        'id = "small_pasta"\n'
        "amount = 8\n"
        'unit = "oz"\n'
        f"{ingredients_extra}"
        "+++"
    )
    (root / "recipes" / "probe-recipe.md").write_text(
        f"{frontmatter}\n\n{cook}", encoding="utf-8"
    )
    return root


def _run_check(root: Path) -> subprocess.CompletedProcess[str]:
    """Run the pantry check CLI against root and return the completed process."""
    return subprocess.run(
        [sys.executable, str(CHECK_SCRIPT), "--root", str(root)],
        cwd=check_pantry.ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


VALID_COOK = (
    "## Cook\n\n"
    "Cook the pasta until 2 minutes before al dente, then drain it and set it aside.\n\n"
    "Toss the pasta with the sauce off the heat and plate it.\n\n"
    "## Reference quantities\n\n"
    "- Small pasta: 8 oz\n"
)

ONE_PARAGRAPH_COOK = (
    "## Cook\n\n"
    "Cook the pasta until tender, drain it, and plate it.\n\n"
    "## Reference quantities\n\n"
    "- Small pasta: 8 oz\n"
)

FIVE_PARAGRAPH_COOK = (
    "## Cook\n\n"
    "Quarter the mushrooms.\n\n"
    "Boil the pasta.\n\n"
    "Sear the mushrooms.\n\n"
    "Build the sauce base.\n\n"
    "Finish and plate.\n\n"
    "## Reference quantities\n\n"
    "- Small pasta: 8 oz\n"
)

WATER_COOK = (
    "## Cook\n\n"
    "Bring 5 to 6 cups of water to a boil in a 12-inch skillet and heat the pan "
    "to 350 F.\n\n"
    "Cook the pasta until 2 minutes before al dente, then drain it and set it aside.\n\n"
    "## Reference quantities\n\n"
    "- Small pasta: 8 oz\n"
)

ABBREVIATED_UNIT_COOK = (
    "## Cook\n\n"
    "Pour 2 tbsp olive oil into the pot before anything else.\n\n"
    "Cook the pasta until 2 minutes before al dente, then drain and plate it.\n\n"
    "## Reference quantities\n\n"
    "- Small pasta: 8 oz\n"
)

SPELLED_OUT_UNIT_COOK = (
    "## Cook\n\n"
    "Pour 2 tablespoons olive oil into the pot before anything else.\n\n"
    "Cook the pasta until 2 minutes before al dente, then drain and plate it.\n\n"
    "## Reference quantities\n\n"
    "- Small pasta: 8 oz\n"
)

OPTIONAL_EXCLUSION_FRONT = """
slug = "optional-exclusion"
title = "Optional Exclusion"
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
optional = true
"""


def test_live_repo_pantry_and_recipes_pass() -> None:
    passed, checks, _ = check_pantry.run_pantry_check(
        check_pantry.ROOT, write_report=False
    )
    assert passed is True
    assert any(c["name"] == "recipe:cremini-yolk-glaze-pasta" for c in checks)


def test_cooked_recipe_satisfies_flow_notation() -> None:
    rpath = check_pantry.ROOT / "recipes" / "cremini-yolk-glaze-pasta.md"
    _, body = check_pantry.parse_recipe_file(rpath)
    errors = check_pantry.validate_flow_notation(rpath.name, body, _live_items())
    assert errors == []
    cook = [
        content
        for name, content in check_pantry.parse_markdown_sections(body)
        if name.lower() == "cook"
    ][0]
    assert len(check_pantry.split_paragraphs(cook)) == 3


def test_live_recipe_requires_the_meat_and_the_brightener() -> None:
    """Pork and fresh citrus acid are required, while white wine stays optional.

    Cook #1 proved that mushroom plus tallow plus cheese is flat on its own, and
    that umami alone (soy sauce, morels) does not fill the gap. This pins the
    meat and the fresh citrus brightener (lemon/lime) so a later edit cannot
    quietly demote them back to optional garnishes, pins the meat as the flexible
    cured_pork family rather than a bacon-specific id, and confirms dry_white_wine
    remains optional because it is explicitly_absent from the kitchen baseline.
    """
    rpath = check_pantry.ROOT / "recipes" / "cremini-yolk-glaze-pasta.md"
    meta, _ = check_pantry.parse_recipe_file(rpath)
    required = {
        ing["id"]: ing for ing in meta["ingredients"] if not ing.get("optional")
    }
    all_ingredients = {ing["id"]: ing for ing in meta["ingredients"]}
    assert "cured_pork" in required, "the recipe needs a real cured-pork anchor"
    assert "lemon" in required, "fresh citrus acid at plating is a required axis"
    assert "dry_white_wine" in all_ingredients
    assert all_ingredients["dry_white_wine"].get("optional") is True
    assert "cured_pork" not in meta.get("exclusions", [])
    assert "costco_pesto" in meta.get("exclusions", [])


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


def test_optional_ingredient_listed_in_exclusions_is_rejected(tmp_path: Path) -> None:
    _, items_by_id = check_pantry.validate_pantry_data(_sample_pantry())
    rpath = tmp_path / "optional-exclusion.md"
    _write_recipe(rpath, OPTIONAL_EXCLUSION_FRONT)
    r_errors, summary = check_pantry.validate_recipe(rpath, items_by_id)
    assert summary["passed"] is False
    assert any(
        "optional ingredient" in e and "listed in exclusions" in e for e in r_errors
    )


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
    assert by_id["pecorino_romano"]["scaled_amount"] == pytest.approx(1.0)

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


def test_inline_ingredient_quantities_rejected_in_every_unit_spelling() -> None:
    items_by_id = _live_items()
    for phrase in (
        "2 tbsp olive oil",
        "2 tablespoons olive oil",
        "8 ounces of cremini mushrooms",
        "2 cloves garlic",
        "1.5 tbsp beef tallow",
    ):
        hits = check_pantry.find_inline_ingredient_quantities(
            f"Pour {phrase} into the pot.", items_by_id
        )
        assert hits, f"expected {phrase!r} to be rejected"


def test_non_ingredient_quantities_are_permitted() -> None:
    items_by_id = _live_items()
    body = (
        "Bring 5 to 6 cups of water to a boil in a 12-inch skillet and heat the pan "
        "to 350 F, then cook the pasta until 2 minutes before al dente."
    )
    assert check_pantry.find_inline_ingredient_quantities(body, items_by_id) == []
    assert (
        check_pantry.validate_flow_notation("probe.md", WATER_COOK, items_by_id) == []
    )


def test_cook_paragraph_count_is_enforced() -> None:
    items_by_id = _live_items()
    one = check_pantry.validate_flow_notation(
        "probe.md", ONE_PARAGRAPH_COOK, items_by_id
    )
    assert any("stage paragraphs" in e for e in one)
    five = check_pantry.validate_flow_notation(
        "probe.md", FIVE_PARAGRAPH_COOK, items_by_id
    )
    assert any("stage paragraphs" in e for e in five)
    assert (
        check_pantry.validate_flow_notation("probe.md", VALID_COOK, items_by_id) == []
    )


def test_startup_failure_still_writes_failure_receipt(tmp_path: Path) -> None:
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "pantry.json").write_text("{not valid json", encoding="utf-8")
    passed, checks, report_path = check_pantry.run_pantry_check(tmp_path)
    assert passed is False
    assert any(c["name"] == "startup-error" for c in checks)
    assert report_path is not None
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["passed"] is False


def test_unlink_failure_writes_failure_receipt_instead_of_traceback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    receipt = tmp_path / "build" / "reports" / "pantry-check" / "receipt.json"
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text('{"passed": true}\n', encoding="utf-8")

    def boom(root: Path, mode: str) -> Path:
        raise OSError("stale receipt could not be unlinked")

    monkeypatch.setattr(check_pantry.receipts, "unlink_stale_receipt", boom)
    passed, checks, report_path = check_pantry.run_pantry_check(tmp_path)
    assert passed is False
    assert any(c["name"] == "startup-error" for c in checks)
    assert report_path is not None
    payload = json.loads(report_path.read_text(encoding="utf-8"))
    assert payload["passed"] is False


def test_scope_reflects_the_checks_that_actually_ran() -> None:
    passed_checks = [{"name": "pantry-schema", "passed": True, "detail": ""}]
    without_receipt = check_pantry.build_scope(passed_checks, receipt_written=False)
    assert not any("receipt" in claim for claim in without_receipt["proves"])
    assert any("receipt" in claim for claim in without_receipt["does_not_prove"])

    failed_checks = [{"name": "pantry-schema", "passed": False, "detail": "boom"}]
    failed_scope = check_pantry.build_scope(failed_checks, receipt_written=True)
    assert not any("pantry.json" in claim for claim in failed_scope["proves"])
    assert any("pantry.json" in claim for claim in failed_scope["does_not_prove"])

    empty_scope = check_pantry.build_scope(
        [{"name": "recipes-present", "passed": False, "detail": "none"}],
        receipt_written=True,
    )
    assert not any("recipes/" in claim for claim in empty_scope["proves"])
    assert any("no recipe file was checked" in c for c in empty_scope["does_not_prove"])


def test_written_receipt_scope_matches_the_run(tmp_path: Path) -> None:
    _write_probe_repo(tmp_path, VALID_COOK)
    passed, _, report_path = check_pantry.run_pantry_check(tmp_path)
    assert passed is True
    assert report_path is not None
    scope = json.loads(report_path.read_text(encoding="utf-8"))["scope"]
    assert any("pantry.json" in claim for claim in scope["proves"])
    assert any("probe-recipe" in claim for claim in scope["proves"])
    assert any("receipt" in claim for claim in scope["proves"])
    assert not any("no recipe file was checked" in c for c in scope["does_not_prove"])


@pytest.mark.complete
@pytest.mark.parametrize(
    ("case", "cook", "frontmatter_extra", "ingredients_extra", "expected"),
    [
        ("abbreviated_unit", ABBREVIATED_UNIT_COOK, "", "", 1),
        ("spelled_out_unit", SPELLED_OUT_UNIT_COOK, "", "", 1),
        ("water_volume", WATER_COOK, "", "", 0),
        ("one_paragraph", ONE_PARAGRAPH_COOK, "", "", 1),
        ("five_paragraphs", FIVE_PARAGRAPH_COOK, "", "", 1),
        (
            "optional_exclusion",
            VALID_COOK,
            'exclusions = ["heavy_cream"]',
            '\n[[ingredients]]\nid = "heavy_cream"\namount = 100\nunit = "ml"\n'
            "optional = true\n",
            1,
        ),
    ],
)
def test_cli_probe_exit_codes(
    tmp_path: Path,
    case: str,
    cook: str,
    frontmatter_extra: str,
    ingredients_extra: str,
    expected: int,
) -> None:
    _write_probe_repo(
        tmp_path,
        cook,
        frontmatter_extra=frontmatter_extra,
        ingredients_extra=ingredients_extra,
    )
    proc = _run_check(tmp_path)
    assert proc.returncode == expected, f"{case}: {proc.stdout}{proc.stderr}"


@pytest.mark.complete
def test_cli_probe_cooked_recipe_passes() -> None:
    proc = _run_check(check_pantry.ROOT)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "[PASS] recipe:cremini-yolk-glaze-pasta" in proc.stdout


def test_pasta_water_is_not_an_ingredient_quantity() -> None:
    """ "2 cups pasta water" measures water, not pasta, so the Cook block must allow it."""
    items_by_id = _live_items()
    for phrase in (
        "Add 2 cups pasta water and toss.",
        "Stir in 1 cup pasta water.",
        "Add 3 cups of pasta water.",
        "Loosen with 1/2 cup pasta water.",
    ):
        assert (
            check_pantry.find_inline_ingredient_quantities(phrase, items_by_id) == []
        ), phrase


def test_optional_freshness_metadata_validation() -> None:
    payload = _sample_pantry()
    payload["items"][0]["purchased_at"] = "2026-12-07"
    payload["items"][0]["perishability"] = "quick"
    payload["items"][0]["quantity_note"] = "24 oz pack"
    errors, _ = check_pantry.validate_pantry_data(payload)
    assert errors == []

    bad = _sample_pantry()
    bad["items"][0]["purchased_at"] = "2026-02-30"
    bad["items"][0]["perishability"] = "rotten"
    bad["items"][0]["quantity_note"] = "   "
    bad_errors, _ = check_pantry.validate_pantry_data(bad)
    assert any("invalid purchased_at calendar date" in e for e in bad_errors)
    assert any("invalid perishability" in e for e in bad_errors)
    assert any("quantity_note" in e for e in bad_errors)

"""Pantry inventory and recipe contract checker."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path
from typing import Any

if __package__:
    from . import receipts
else:
    import receipts

ROOT = Path(__file__).resolve().parents[1]

VALID_ITEM_STATUSES = frozenset(
    {"confirmed_on_hand", "reserve", "assumed_staple", "explicitly_absent"}
)
VALID_RECIPE_STATUSES = frozenset({"proposed", "cooked", "tuned"})
VALID_SAUCE_WEIGHTS = frozenset({"light", "medium", "heavy"})
FRONTMATTER_RE = re.compile(r"\A\+\+\+\r?\n(.*?)\r?\n\+\+\+\r?\n(.*)\Z", re.DOTALL)
SECTION_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
INLINE_MEASUREMENT_RE = re.compile(
    r"\b\d+(?:[./]\d+)?\s*(?:oz|lb|lbs|cups?|tbsp|tsp|g|kg|ml|l|cloves?|yolks?|eggs?)\b",
    re.IGNORECASE,
)
FRAGMENTED_LINE_RE = re.compile(r"^\s*(?:###\s+|[-*]\s+|\d+\.\s+)", re.MULTILINE)

PANTRY_CHECK_SCOPE = {
    "proves": [
        "data/pantry.json conforms to schema v1 with unique IDs and valid stock statuses",
        "Every recipes/*.md file has valid +++ TOML frontmatter and matching slug",
        "Every recipe follows Pantry Flow Notation (single measurement-free ## Cook prose block before ## Reference quantities)",
        "Every recipe ingredient, exclusion, and variant reference resolves to data/pantry.json",
        "No required recipe ingredient conflicts with the recipe's exclusions or explicitly_absent pantry items",
        "Recipe anchor ingredient and scaling quantities are positive numbers",
    ],
    "does_not_prove": [
        "Physical kitchen inventory accuracy or freshness",
        "Taste balance, seasoning, or stovetop emulsion execution (record kitchen runs in recipe tasting logs)",
    ],
}


def parse_markdown_sections(body: str) -> list[tuple[str, str]]:
    """Return ordered list of (heading, content) pairs for level-2 ## sections."""
    matches = list(SECTION_HEADING_RE.finditer(body))
    sections: list[tuple[str, str]] = []
    for idx, match in enumerate(matches):
        heading = match.group(1).strip()
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(body)
        sections.append((heading, body[start:end].strip()))
    return sections


def validate_flow_notation(filename: str, body: str) -> list[str]:
    """Enforce Pantry Flow Notation on a recipe's Markdown body."""
    errors: list[str] = []
    if not body:
        return [f"{filename}: Markdown recipe body must not be empty"]

    sections = parse_markdown_sections(body)
    names = [name.lower() for name, _ in sections]
    if "cook" not in names:
        errors.append(f"{filename}: missing required '## Cook' section")
    if "reference quantities" not in names:
        errors.append(f"{filename}: missing required '## Reference quantities' section")
    if "cook" in names and "reference quantities" in names:
        if names.index("cook") >= names.index("reference quantities"):
            errors.append(
                f"{filename}: '## Cook' must appear before '## Reference quantities'"
            )

    for name, content in sections:
        if name.lower() == "cook":
            if not content:
                errors.append(f"{filename}: '## Cook' section must not be empty")
                continue
            if FRAGMENTED_LINE_RE.search(content):
                errors.append(
                    f"{filename}: '## Cook' must be one cohesive prose block without "
                    "sub-headings or bullet/numbered step shortcuts"
                )
            meas_hits = INLINE_MEASUREMENT_RE.findall(content)
            if meas_hits:
                errors.append(
                    f"{filename}: '## Cook' must omit inline ingredient quantities "
                    f"(found: {', '.join(meas_hits)}; keep amounts in '## Reference quantities')"
                )
    return errors


def load_pantry(root: Path = ROOT) -> dict[str, Any]:
    """Load data/pantry.json."""
    path = root / "data" / "pantry.json"
    return json.loads(path.read_text(encoding="utf-8"))


def parse_recipe_file(path: Path) -> tuple[dict[str, Any], str]:
    """Parse +++ TOML frontmatter and Markdown body from a recipe file."""
    text = path.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError(f"{path.name}: missing +++ TOML frontmatter block")
    frontmatter_raw, body = match.group(1), match.group(2)
    meta = tomllib.loads(frontmatter_raw)
    return meta, body.strip()


def validate_pantry_data(
    data: dict[str, Any],
) -> tuple[list[str], dict[str, dict[str, Any]]]:
    """Validate pantry JSON and return (errors, items_by_id)."""
    errors: list[str] = []
    items_by_id: dict[str, dict[str, Any]] = {}

    if data.get("schema_version") != 1:
        errors.append(f"schema_version must be 1, got {data.get('schema_version')!r}")

    items = data.get("items")
    if not isinstance(items, list) or not items:
        errors.append("items must be a non-empty list")
        return errors, items_by_id

    for idx, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"items[{idx}] must be an object")
            continue
        item_id = item.get("id")
        if not isinstance(item_id, str) or not re.fullmatch(r"[a-z0-9_]+", item_id):
            errors.append(f"items[{idx}].id must be snake_case string, got {item_id!r}")
            continue
        if item_id in items_by_id:
            errors.append(f"duplicate pantry item id {item_id!r}")
            continue
        status = item.get("status")
        if status not in VALID_ITEM_STATUSES:
            errors.append(f"item {item_id!r}: invalid status {status!r}")
        for field in ("name", "category", "default_unit"):
            val = item.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.append(f"item {item_id!r}: missing non-empty {field}")
        items_by_id[item_id] = item

    return errors, items_by_id


def validate_recipe(
    path: Path, items_by_id: dict[str, dict[str, Any]]
) -> tuple[list[str], dict[str, Any]]:
    """Validate one recipe file against pantry inventory and return (errors, summary)."""
    errors: list[str] = []
    try:
        meta, body = parse_recipe_file(path)
    except Exception as exc:
        return [str(exc)], {"file": path.name, "passed": False}

    slug = meta.get("slug")
    if slug != path.stem:
        errors.append(
            f"{path.name}: frontmatter slug {slug!r} does not match {path.stem!r}"
        )

    title = meta.get("title")
    if not isinstance(title, str) or not title.strip():
        errors.append(f"{path.name}: title must be a non-empty string")

    status = meta.get("status")
    if status not in VALID_RECIPE_STATUSES:
        errors.append(
            f"{path.name}: status must be one of {sorted(VALID_RECIPE_STATUSES)}"
        )

    servings = meta.get("servings")
    if not isinstance(servings, (int, float)) or servings <= 0:
        errors.append(f"{path.name}: servings must be a positive number")

    sauce_weight = meta.get("sauce_weight")
    if sauce_weight not in VALID_SAUCE_WEIGHTS:
        errors.append(
            f"{path.name}: sauce_weight must be one of {sorted(VALID_SAUCE_WEIGHTS)}"
        )

    exclusions = meta.get("exclusions", [])
    if not isinstance(exclusions, list):
        errors.append(f"{path.name}: exclusions must be a list")
        exclusions = []
    for ex_id in exclusions:
        if ex_id not in items_by_id:
            errors.append(
                f"{path.name}: exclusion {ex_id!r} not defined in data/pantry.json"
            )
    exclusion_set = set(exclusions)

    ingredients = meta.get("ingredients")
    if not isinstance(ingredients, list) or not ingredients:
        errors.append(f"{path.name}: ingredients must be a non-empty list")
        ingredients = []

    ingredient_ids: set[str] = set()
    stock_counts = {
        "confirmed_on_hand": 0,
        "reserve": 0,
        "assumed_staple": 0,
        "explicitly_absent": 0,
    }
    for idx, ing in enumerate(ingredients):
        if not isinstance(ing, dict):
            errors.append(f"{path.name}: ingredients[{idx}] must be a table")
            continue
        ing_id = ing.get("id")
        optional = bool(ing.get("optional", False))
        amount = ing.get("amount")
        unit = ing.get("unit")
        if not isinstance(ing_id, str) or ing_id not in items_by_id:
            errors.append(
                f"{path.name}: ingredient {ing_id!r} not defined in data/pantry.json"
            )
            continue
        ingredient_ids.add(ing_id)
        if not isinstance(amount, (int, float)) or amount <= 0:
            errors.append(f"{path.name}: ingredient {ing_id!r} amount must be > 0")
        if not isinstance(unit, str) or not unit.strip():
            errors.append(f"{path.name}: ingredient {ing_id!r} unit must be non-empty")

        pantry_status = items_by_id[ing_id]["status"]
        if not optional:
            stock_counts[pantry_status] += 1
            if ing_id in exclusion_set:
                errors.append(
                    f"{path.name}: required ingredient {ing_id!r} is listed in exclusions"
                )
            if pantry_status == "explicitly_absent":
                errors.append(
                    f"{path.name}: required ingredient {ing_id!r} is explicitly_absent in pantry"
                )

    anchor = meta.get("anchor_ingredient")
    if not isinstance(anchor, str) or anchor not in ingredient_ids:
        errors.append(
            f"{path.name}: anchor_ingredient {anchor!r} must be listed in ingredients"
        )

    variants = meta.get("variants", [])
    if not isinstance(variants, list):
        errors.append(f"{path.name}: variants must be a list")
        variants = []
    for v_idx, variant in enumerate(variants):
        if not isinstance(variant, dict):
            errors.append(f"{path.name}: variants[{v_idx}] must be a table")
            continue
        v_slug = variant.get("slug")
        if not isinstance(v_slug, str) or not v_slug.strip():
            errors.append(f"{path.name}: variants[{v_idx}] missing slug")
        for add_id in variant.get("adds", []):
            if add_id not in items_by_id:
                errors.append(
                    f"{path.name}: variant {v_slug!r} adds unknown pantry item {add_id!r}"
                )
            if add_id in exclusion_set:
                errors.append(
                    f"{path.name}: variant {v_slug!r} adds excluded item {add_id!r}"
                )
        for src_id, dst_id in variant.get("swaps", {}).items():
            if src_id not in ingredient_ids:
                errors.append(
                    f"{path.name}: variant {v_slug!r} swaps non-recipe ingredient {src_id!r}"
                )
            if dst_id not in items_by_id:
                errors.append(
                    f"{path.name}: variant {v_slug!r} swaps to unknown pantry item {dst_id!r}"
                )
            if dst_id in exclusion_set:
                errors.append(
                    f"{path.name}: variant {v_slug!r} swaps to excluded item {dst_id!r}"
                )

    errors.extend(validate_flow_notation(path.name, body))

    summary = {
        "slug": slug,
        "file": path.name,
        "status": status,
        "sauce_weight": sauce_weight,
        "required_stock_counts": stock_counts,
        "variant_count": len(variants),
        "passed": not errors,
    }
    return errors, summary


def scale_ingredients(
    meta: dict[str, Any],
    *,
    servings: float | None = None,
    anchor_amount: float | None = None,
    variant_slug: str | None = None,
) -> tuple[float, list[dict[str, Any]]]:
    """Scale recipe ingredients by servings or anchor_ingredient amount."""
    if servings is not None and anchor_amount is not None:
        raise ValueError("specify at most one of servings or anchor_amount")

    base_servings = float(meta["servings"])
    ingredients = [dict(item) for item in meta["ingredients"]]

    if variant_slug:
        variants = {v["slug"]: v for v in meta.get("variants", [])}
        if variant_slug not in variants:
            raise ValueError(f"unknown variant {variant_slug!r}")
        variant = variants[variant_slug]
        swaps = variant.get("swaps", {})
        for item in ingredients:
            if item["id"] in swaps:
                item["id"] = swaps[item["id"]]
                item["swapped_by_variant"] = variant_slug

    if servings is not None:
        if servings <= 0:
            raise ValueError("servings must be positive")
        factor = float(servings) / base_servings
    elif anchor_amount is not None:
        if anchor_amount <= 0:
            raise ValueError("anchor_amount must be positive")
        anchor_id = meta["anchor_ingredient"]
        anchor_base = next(
            float(i["amount"]) for i in meta["ingredients"] if i["id"] == anchor_id
        )
        factor = float(anchor_amount) / anchor_base
    else:
        factor = 1.0

    scaled: list[dict[str, Any]] = []
    for item in ingredients:
        row = dict(item)
        row["scaled_amount"] = round(float(item["amount"]) * factor, 2)
        scaled.append(row)
    return factor, scaled


def run_pantry_check(
    root: Path = ROOT, *, write_report: bool = True
) -> tuple[bool, list[dict[str, Any]], Path | None]:
    """Validate pantry.json and all recipes/*.md, writing build/reports/pantry-check/receipt.json."""
    if write_report:
        receipts.unlink_stale_receipt(root, "pantry-check")

    checks: list[dict[str, Any]] = []
    recipe_summaries: list[dict[str, Any]] = []
    try:
        pantry_data = load_pantry(root)
        pantry_errors, items_by_id = validate_pantry_data(pantry_data)
        checks.append(
            {
                "name": "pantry-schema",
                "passed": not pantry_errors,
                "detail": (
                    f"{len(items_by_id)} pantry items validated"
                    if not pantry_errors
                    else "; ".join(pantry_errors)
                ),
            }
        )

        recipes_dir = root / "recipes"
        recipe_files = sorted(recipes_dir.glob("*.md")) if recipes_dir.is_dir() else []
        if not recipe_files:
            checks.append(
                {
                    "name": "recipes-present",
                    "passed": False,
                    "detail": "no recipe files found under recipes/",
                }
            )
        else:
            for rpath in recipe_files:
                r_errors, r_summary = validate_recipe(rpath, items_by_id)
                recipe_summaries.append(r_summary)
                checks.append(
                    {
                        "name": f"recipe:{rpath.stem}",
                        "passed": not r_errors,
                        "detail": (
                            f"status={r_summary['status']}, variants={r_summary['variant_count']}"
                            if not r_errors
                            else "; ".join(r_errors)
                        ),
                    }
                )

        passed = all(c["passed"] for c in checks)
    except Exception as exc:
        checks.append({"name": "startup-error", "passed": False, "detail": str(exc)})
        passed = False

    report_path: Path | None = None
    if write_report:
        report_path = receipts.write_receipt(
            root,
            "pantry-check",
            scope=PANTRY_CHECK_SCOPE,
            checks=checks,
            passed=passed,
            extra={"recipes": recipe_summaries},
        )
    return passed, checks, report_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate pantry inventory and recipes."
    )
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)

    passed, checks, report_path = run_pantry_check(args.root.resolve())
    for item in checks:
        mark = "PASS" if item["passed"] else "FAIL"
        print(f"[{mark}] {item['name']}: {item['detail']}")
    if report_path is not None:
        print(f"Receipt: {report_path}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())

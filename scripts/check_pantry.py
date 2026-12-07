"""Pantry inventory and recipe contract checker."""

from __future__ import annotations

import argparse
import datetime as dt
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
VALID_PERISHABILITIES = frozenset({"quick", "moderate", "freezer", "shelf_stable"})
ISO_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
VALID_RECIPE_STATUSES = frozenset({"proposed", "cooked", "tuned"})
VALID_SAUCE_WEIGHTS = frozenset({"light", "medium", "heavy"})
FRONTMATTER_RE = re.compile(r"\A\+\+\+\r?\n(.*?)\r?\n\+\+\+\r?\n(.*)\Z", re.DOTALL)
SECTION_HEADING_RE = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)
FRAGMENTED_LINE_RE = re.compile(r"^\s*(?:###\s+|[-*]\s+|\d+\.\s+)", re.MULTILINE)

# --- Inline ingredient quantity detection ---------------------------------
#
# Cook prose is measurement-free for ingredients: every amount belongs in
# "## Reference quantities". A quantity is only an error when it measures a
# pantry ingredient, so time, temperature, water volume, and pan size stay
# allowed, and every unit is recognized in abbreviated and spelled-out form.

_UNIT_KIND_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "volume",
        (
            "fluid ounce",
            "fluid ounces",
            "milliliter",
            "milliliters",
            "tablespoon",
            "tablespoons",
            "teaspoon",
            "teaspoons",
            "gallon",
            "gallons",
            "liter",
            "liters",
            "pint",
            "pints",
            "quart",
            "quarts",
            "cup",
            "cups",
            "ml",
            "tbsp",
            "tsp",
        ),
    ),
    (
        "weight",
        (
            "kilogram",
            "kilograms",
            "ounce",
            "ounces",
            "pound",
            "pounds",
            "gram",
            "grams",
            "kg",
            "lb",
            "lbs",
            "oz",
            "g",
        ),
    ),
    (
        "count",
        (
            "bunch",
            "bunches",
            "clove",
            "cloves",
            "piece",
            "pieces",
            "slice",
            "slices",
            "sprig",
            "sprigs",
            "stalk",
            "stalks",
            "yolk",
            "yolks",
            "egg",
            "eggs",
            "head",
            "heads",
            "can",
            "cans",
            "pinch",
            "pinches",
        ),
    ),
    (
        "time",
        (
            "minute",
            "minutes",
            "second",
            "seconds",
            "hour",
            "hours",
            "mins",
            "hrs",
            "min",
            "sec",
            "secs",
            "hr",
        ),
    ),
    ("temperature", ("degree", "degrees", "fahrenheit", "celsius")),
    ("length", ("inch", "inches")),
)

UNIT_KINDS: dict[str, str] = {
    unit: kind for kind, units in _UNIT_KIND_GROUPS for unit in units
}

# Quantity kinds that never describe an ingredient amount.
NON_INGREDIENT_UNIT_KINDS = frozenset({"time", "temperature"})

_NUMBER_PATTERN = r"(?:\d+\s*/\s*\d+|\d+(?:[.,]\d+)?)"
_RANGE_PATTERN = (
    rf"{_NUMBER_PATTERN}(?:\s*(?:to|or|-|\u2013|\u2014)\s*{_NUMBER_PATTERN})?"
)
_UNIT_PATTERN = "|".join(
    re.escape(unit) for unit in sorted(UNIT_KINDS, key=len, reverse=True)
)
QUANTITY_RE = re.compile(
    rf"\b(?P<number>{_RANGE_PATTERN})\s*[-\u2013]?\s*(?P<unit>{_UNIT_PATTERN})\b",
    re.IGNORECASE,
)

# Tokens that end the noun phrase a quantity governs.
SCOPE_STOP_WORDS = frozenset(
    """
    about above after again against all also am and another any are around as
    at back be been before being below between both but by can cannot could did
    do does doing done down during each either else even every few for from
    further had has have having he her here hers herself him himself his how
    i if in into is it its itself just like may me might more most much must my
    myself neither no nor not now off on once one only or other otherwise our
    ours ourselves out over own per rather same she should since so some such
    than that their theirs them themselves then there these they this those
    through to too under until up upon us very was we were what when where
    whether which while who whom whose why will with within without would you
    your yours yourself yourselves
    """.split()
)

# Words that keep the noun phrase open instead of ending it.
SCOPE_CONNECTORS = frozenset({"a", "an", "of", "the"})

# Words that never form an ingredient phrase on their own.
KEYWORD_STOP_WORDS = SCOPE_STOP_WORDS | SCOPE_CONNECTORS

# Words that describe preparation or quality rather than an ingredient.
GENERIC_MODIFIER_WORDS = frozenset(
    """
    about aged approximately around beaten chilled coarsely cooked cooled crushed
    cubed diced drained extra finely fresh freshly generic grated ground halved
    heaped large loosely melted minced optional other peeled quartered real
    roughly rinsed roasted shaved shredded sliced small softened standard
    tightly toasted trimmed uncooked virgin washed
    """.split()
)

# Number of tokens inspected after a unit when scoping a quantity.
SCOPE_MAX_TOKENS = 6

# A Cook block is split into this many stage paragraphs.
COOK_PARAGRAPH_MIN = 2
COOK_PARAGRAPH_MAX = 3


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


def split_paragraphs(content: str) -> list[str]:
    """Split a section body into its blank-line-separated paragraphs."""
    return [
        block.strip()
        for block in re.split(r"\n[ \t]*\n", content.strip())
        if block.strip()
    ]


def _name_phrases(name: str) -> list[str]:
    """Return candidate ingredient phrases drawn from a pantry item name."""
    groups = [re.sub(r"\([^)]*\)", " ", name), *re.findall(r"\(([^)]*)\)", name)]
    phrases: set[str] = set()
    for group in groups:
        for segment in re.split(r",|/| or | and ", group):
            words = re.findall(r"[a-z0-9'\-]+", segment.lower())
            if not words:
                continue
            for size in (1, 2, 3):
                for start in range(len(words) - size + 1):
                    phrase = words[start : start + size]
                    if all(word in KEYWORD_STOP_WORDS for word in phrase):
                        continue
                    if all(word in GENERIC_MODIFIER_WORDS for word in phrase):
                        continue
                    phrases.add(" ".join(phrase))
    return sorted(phrases)


def ingredient_keywords(
    items_by_id: dict[str, dict[str, Any]],
) -> list[tuple[str, ...]]:
    """Return word tuples that identify a pantry ingredient in prose."""
    keywords: set[tuple[str, ...]] = set()
    for item_id, item in items_by_id.items():
        candidates = [str(item.get("name", "")), item_id.replace("_", " ")]
        for candidate in candidates:
            for phrase in _name_phrases(candidate):
                keywords.add(tuple(phrase.split()))
    return sorted(keywords, key=lambda keyword: (-len(keyword), keyword))


def _scope_phrase(text: str, start: int) -> list[tuple[str, int, int]]:
    """Return (token, start, end) for the tokens a quantity can govern."""
    tail = text[start:]
    cut = tail.find("\n\n")
    if cut != -1:
        tail = tail[:cut]
    tokens: list[tuple[str, int, int]] = []
    for match in re.finditer(r"[A-Za-z0-9'\-]+|[.,;:!?()]", tail):
        token = match.group(0)
        if token in {".", ";", ":", "!", "?", "(", ")"}:
            break
        if token == ",":
            continue
        if any(char.isdigit() for char in token):
            break
        lowered = token.lower()
        if lowered in SCOPE_STOP_WORDS:
            break
        tokens.append((lowered, start + match.start(), start + match.end()))
        if len(tokens) >= SCOPE_MAX_TOKENS:
            break
    return tokens


def _match_keyword(
    tokens: list[tuple[str, int, int]], keywords: list[tuple[str, ...]]
) -> tuple[str, int, int] | None:
    """Return the matched keyword, its token index, and its width."""
    words = [token[0] for token in tokens]
    for keyword in keywords:
        width = len(keyword)
        for index in range(len(words) - width + 1):
            if tuple(words[index : index + width]) == keyword:
                return " ".join(keyword), index, width
    return None


def find_inline_ingredient_quantities(
    content: str, items_by_id: dict[str, dict[str, Any]]
) -> list[str]:
    """Return the inline ingredient quantities found in a Cook block."""
    keywords = ingredient_keywords(items_by_id)
    hits: list[str] = []
    for match in QUANTITY_RE.finditer(content):
        kind = UNIT_KINDS[match.group("unit").lower()]
        if kind in NON_INGREDIENT_UNIT_KINDS:
            continue
        tokens = _scope_phrase(content, match.end())
        matched = _match_keyword(tokens, keywords)
        if matched is None:
            continue
        _, index, width = matched
        # The ingredient noun has to close the noun phrase. Without this, a
        # phrase like "2 cups pasta water" matches the single-word keyword
        # "pasta" and reports a quantity for an ingredient the sentence is not
        # measuring, which rejects a legitimate Cook narrative.
        if index + width != len(tokens):
            continue
        end = tokens[index + width - 1][2]
        hits.append(" ".join(content[match.start() : end].split()))
    return hits


def validate_flow_notation(
    filename: str,
    body: str,
    items_by_id: dict[str, dict[str, Any]] | None = None,
) -> list[str]:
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
            paragraphs = split_paragraphs(content)
            if not COOK_PARAGRAPH_MIN <= len(paragraphs) <= COOK_PARAGRAPH_MAX:
                errors.append(
                    f"{filename}: '## Cook' must contain {COOK_PARAGRAPH_MIN} to "
                    f"{COOK_PARAGRAPH_MAX} stage paragraphs (found {len(paragraphs)})"
                )
            meas_hits = find_inline_ingredient_quantities(content, items_by_id or {})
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
        purchased_at = item.get("purchased_at")
        if purchased_at is not None:
            if not isinstance(purchased_at, str) or not ISO_DATE_RE.fullmatch(
                purchased_at
            ):
                errors.append(
                    f"item {item_id!r}: purchased_at must be YYYY-MM-DD, got {purchased_at!r}"
                )
            else:
                try:
                    dt.date.fromisoformat(purchased_at)
                except ValueError:
                    errors.append(
                        f"item {item_id!r}: invalid purchased_at calendar date {purchased_at!r}"
                    )
        perishability = item.get("perishability")
        if perishability is not None and perishability not in VALID_PERISHABILITIES:
            errors.append(f"item {item_id!r}: invalid perishability {perishability!r}")
        quantity_note = item.get("quantity_note")
        if quantity_note is not None and (
            not isinstance(quantity_note, str) or not quantity_note.strip()
        ):
            errors.append(f"item {item_id!r}: quantity_note must be a non-empty string")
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
        if ing_id in exclusion_set:
            role = "optional ingredient" if optional else "required ingredient"
            errors.append(f"{path.name}: {role} {ing_id!r} is listed in exclusions")
        if not optional:
            stock_counts[pantry_status] += 1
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

    errors.extend(validate_flow_notation(path.name, body, items_by_id))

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


def _scope_claim(check_name: str) -> str | None:
    """Return the receipt claim that a check name covers."""
    if check_name == "pantry-schema":
        return "data/pantry.json conforms to schema v1 with unique IDs and valid stock statuses"
    if check_name.startswith("recipe:"):
        slug = check_name.split(":", 1)[1]
        return (
            f"recipes/{slug}.md has valid +++ TOML frontmatter and follows Pantry Flow "
            "Notation with resolvable ingredients, exclusion parity, and positive "
            "scaling quantities"
        )
    return None


def build_scope(
    checks: list[dict[str, Any]], *, receipt_written: bool = False
) -> dict[str, list[str]]:
    """Build the receipt scope from the checks that actually ran."""
    proves: list[str] = []
    does_not_prove: list[str] = [
        "Physical kitchen inventory accuracy or freshness",
        "Taste balance, seasoning, or stovetop emulsion execution (record kitchen runs in recipe tasting logs)",
    ]

    for check in checks:
        claim = _scope_claim(check["name"])
        if claim is None:
            continue
        if check["passed"]:
            proves.append(claim)
        else:
            does_not_prove.append(f"{claim} (the {check['name']} check failed)")

    if not any(check["name"].startswith("recipe:") for check in checks):
        does_not_prove.append(
            "Any recipe-level contract (no recipe file was checked in this run)"
        )

    if receipt_written:
        proves.append(
            "A machine-readable receipt was written to build/reports/pantry-check/receipt.json"
        )
    else:
        does_not_prove.append(
            "A machine-readable receipt (no receipt was written in this run)"
        )

    return {"proves": proves, "does_not_prove": does_not_prove}


def run_pantry_check(
    root: Path = ROOT, *, write_report: bool = True
) -> tuple[bool, list[dict[str, Any]], Path | None]:
    """Validate pantry.json and all recipes/*.md, writing build/reports/pantry-check/receipt.json."""
    checks: list[dict[str, Any]] = []
    recipe_summaries: list[dict[str, Any]] = []
    try:
        if write_report:
            receipts.unlink_stale_receipt(root, "pantry-check")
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
        try:
            report_path = receipts.write_receipt(
                root,
                "pantry-check",
                scope=build_scope(checks, receipt_written=True),
                checks=checks,
                passed=passed,
                extra={"recipes": recipe_summaries},
            )
        except Exception as exc:
            checks.append(
                {"name": "receipt-write-error", "passed": False, "detail": str(exc)}
            )
            passed = False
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

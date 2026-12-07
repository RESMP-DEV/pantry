"""Single command dispatcher and kitchen renderer for pantry."""

from __future__ import annotations

import argparse
import datetime as dt
import functools
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

if __package__:
    from . import check_pantry, check_quality, receipts
else:
    import check_pantry
    import check_quality
    import receipts

ROOT = Path(__file__).resolve().parents[1]

__version__ = "0.1.0"

STARTER_PANTRY = "data/pantry.starter.json"
RECIPE_TEMPLATE = "data/recipe_template.md"
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")

COMMANDS_HELP = """pantry dispatcher commands:
  quality        Run repository hygiene, Ruff lint/format, and fast unit checks
  check          Validate data/pantry.json and all recipes/*.md contracts
  test-fast      Run fast offline pytest tier (<5s) and write receipt
  test-complete  Run complete subprocess/end-to-end pytest tier and write receipt
  format         Format scripts/ with Ruff
  init           Write a starter data/pantry.json for a new kitchen
  new-recipe <slug>  Write a starter recipe with valid frontmatter
  inventory      Show pantry stock grouped by status
  use-soon       Pull-based view of perishable stock and matching ready recipes
  recipes        List recipes and pantry readiness
  show <slug>    Render and optionally scale a recipe for kitchen use
"""


class PantryUserError(Exception):
    """An ordinary user-facing error, reported as one line with a non-zero exit."""


def _report_user_error(message: str) -> int:
    """Print one error line on stderr and return the CLI exit code."""
    print(f"Error: {message}", file=sys.stderr)
    return 1


def _user_errors(func):
    """Turn ordinary errors into one stderr line and a non-zero exit code.

    Kitchen verbs are driven by hand at the stove, so a bad flag, an unknown
    variant, or an unreadable pantry file must read as a sentence rather than
    a traceback.
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> int:
        try:
            return func(*args, **kwargs)
        except PantryUserError as exc:
            return _report_user_error(str(exc))
        except (ValueError, KeyError, OSError) as exc:
            return _report_user_error(f"{type(exc).__name__}: {exc}")

    return wrapper


def _load_pantry(root: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Load and validate data/pantry.json, reporting problems as user errors."""
    path = root / "data" / "pantry.json"
    try:
        data = check_pantry.load_pantry(root)
    except FileNotFoundError:
        raise PantryUserError(f"data/pantry.json not found at {path}") from None
    except json.JSONDecodeError as exc:
        raise PantryUserError(f"data/pantry.json is not valid JSON: {exc}") from None
    except OSError as exc:
        raise PantryUserError(f"cannot read data/pantry.json: {exc}") from None
    try:
        errors, items_by_id = check_pantry.validate_pantry_data(data)
    except Exception as exc:
        raise PantryUserError(
            f"data/pantry.json could not be validated: {type(exc).__name__}: {exc}"
        ) from None
    if errors:
        raise PantryUserError(f"data/pantry.json is invalid: {'; '.join(errors)}")
    return data, items_by_id


def _run_pytest_tier(root: Path, mode: str, marker_expr: str) -> int:
    try:
        receipts.unlink_stale_receipt(root, mode)
    except OSError as exc:
        receipts.write_receipt(
            root,
            mode,
            scope={
                "proves": [],
                "does_not_prove": [f"Stale {mode} receipt could not be cleared: {exc}"],
            },
            checks=[
                {
                    "name": mode,
                    "passed": False,
                    "detail": f"could not clear stale receipt: {exc}",
                }
            ],
            passed=False,
        )
        print(f"[FAIL] could not clear stale receipt: {exc}", file=sys.stderr)
        return 1

    pytest_bin = shutil.which("pytest")
    if not pytest_bin:
        receipts.write_receipt(
            root,
            mode,
            scope={
                "proves": [],
                "does_not_prove": ["pytest missing on PATH; no tests executed"],
            },
            checks=[
                {"name": mode, "passed": False, "detail": "pytest not found on PATH"}
            ],
            passed=False,
        )
        print("[FAIL] pytest not found on PATH", file=sys.stderr)
        return 1

    interpreter, interpreter_version = receipts.resolve_python_interpreter(pytest_bin)
    cmd = [pytest_bin, "-v", "-m", marker_expr]
    proc = subprocess.run(cmd, cwd=root, check=False)
    passed = proc.returncode == 0
    scope = {
        "proves": [f"pytest -m {marker_expr!r} passed on current checkout"],
        "does_not_prove": [
            "Real stovetop execution or taste verification",
            (
                "Complete subprocess tests (run `just test-complete`)"
                if mode == "test-fast"
                else "Performance benchmarking under large recipe catalogs"
            ),
        ],
    }
    report_path = receipts.write_receipt(
        root,
        mode,
        scope=scope,
        checks=[
            {
                "name": mode,
                "command": cmd,
                "returncode": proc.returncode,
                "passed": passed,
                "detail": f"exit {proc.returncode}",
                "python": interpreter_version,
                "python_executable": interpreter,
            }
        ],
        passed=passed,
        python_version=interpreter_version,
        python_executable=interpreter,
    )
    print(f"Receipt: {report_path}")
    return 0 if passed else 1


@_user_errors
def cmd_inventory(root: Path, status_filter: str | None) -> int:
    data, _items_by_id = _load_pantry(root)
    order = ("confirmed_on_hand", "reserve", "assumed_staple", "explicitly_absent")
    grouped: dict[str, list[dict]] = {key: [] for key in order}
    for item in data["items"]:
        grouped.setdefault(item["status"], []).append(item)

    statuses = [status_filter] if status_filter else list(order)
    for status in statuses:
        items = grouped.get(status, [])
        if not items:
            continue
        print(f"\n[{status}] ({len(items)})")
        for item in items:
            print(f"  - {item['id']}: {item['name']} ({item['default_unit']})")
            if item.get("notes"):
                print(f"      {item['notes']}")
    return 0


def _infer_perishability(item: dict[str, Any]) -> str:
    """Return explicit perishability or a conservative fallback from category."""
    explicit = item.get("perishability")
    if isinstance(explicit, str) and explicit in check_pantry.VALID_PERISHABILITIES:
        return explicit
    category = str(item.get("category", ""))
    if category == "produce":
        return "quick"
    if category in {"proteins", "dairy_eggs"}:
        return "moderate"
    return "shelf_stable"


def _parse_as_of_date(as_of: str | None) -> dt.date:
    """Parse an optional YYYY-MM-DD reference date."""
    if as_of is None:
        return dt.date.today()
    if not check_pantry.ISO_DATE_RE.fullmatch(as_of):
        raise PantryUserError(f"--as-of must be YYYY-MM-DD, got {as_of!r}")
    try:
        return dt.date.fromisoformat(as_of)
    except ValueError as exc:
        raise PantryUserError(f"invalid --as-of date {as_of!r}: {exc}") from None


def _age_days(purchased_at: str | None, reference_date: dt.date) -> int | None:
    """Return non-negative days since purchase when purchased_at is set."""
    if not isinstance(purchased_at, str):
        return None
    return (reference_date - dt.date.fromisoformat(purchased_at)).days


@_user_errors
def cmd_use_soon(root: Path, *, as_of: str | None = None, as_json: bool = False) -> int:
    """Show confirmed perishables oldest-first alongside matching ready recipes."""
    data, items_by_id = _load_pantry(root)
    ref_date = _parse_as_of_date(as_of)

    buckets: dict[str, list[dict[str, Any]]] = {
        "quick": [],
        "moderate": [],
        "freezer": [],
    }
    for item in data["items"]:
        if item["status"] != "confirmed_on_hand":
            continue
        tier = _infer_perishability(item)
        if tier not in buckets:
            continue
        entry = {
            "id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "perishability": tier,
            "perishability_inferred": "perishability" not in item,
            "purchased_at": item.get("purchased_at"),
            "age_days": _age_days(item.get("purchased_at"), ref_date),
            "quantity_note": item.get("quantity_note"),
            "notes": item.get("notes"),
        }
        buckets[tier].append(entry)

    for items in buckets.values():
        items.sort(
            key=lambda row: (
                row["purchased_at"] is None,
                row["purchased_at"] or "9999-99-99",
                row["id"],
            )
        )

    use_soon_ids = {row["id"] for row in buckets["quick"] + buckets["moderate"]}
    ready_recipes: list[dict[str, Any]] = []
    recipes_dir = root / "recipes"
    if recipes_dir.is_dir():
        for rpath in sorted(recipes_dir.glob("*.md")):
            errors, _summary = check_pantry.validate_recipe(rpath, items_by_id)
            if errors:
                continue
            meta, _body = check_pantry.parse_recipe_file(rpath)
            ing_ids = [
                ing["id"]
                for ing in meta.get("ingredients", [])
                if isinstance(ing, dict) and ing.get("id") in use_soon_ids
            ]
            ready_recipes.append(
                {
                    "slug": meta.get("slug", rpath.stem),
                    "title": meta.get("title", rpath.stem),
                    "status": meta.get("status", "unknown"),
                    "matching_use_soon": ing_ids,
                }
            )
    ready_recipes.sort(
        key=lambda rec: (-len(rec["matching_use_soon"]), str(rec["slug"]))
    )

    payload = {
        "as_of": ref_date.isoformat(),
        "quick": buckets["quick"],
        "moderate": buckets["moderate"],
        "freezer": buckets["freezer"],
        "ready_recipes": ready_recipes,
    }
    if as_json:
        print(json.dumps(payload, indent=2))
        return 0

    print(f"Use-soon check (as of {payload['as_of']}; pull-based):")
    labels = (
        ("quick", "Use first — quick perishables"),
        ("moderate", "Cook soon — moderate shelf life"),
        ("freezer", "Freezer stash"),
    )
    for key, label in labels:
        rows = buckets[key]
        if not rows:
            continue
        print(f"\n[{label}] ({len(rows)})")
        for row in rows:
            tags: list[str] = []
            if row["purchased_at"]:
                age = row["age_days"]
                age_text = f"{age}d ago" if age is not None and age >= 0 else "future"
                tags.append(f"bought {row['purchased_at']}, {age_text}")
            if row["quantity_note"]:
                tags.append(str(row["quantity_note"]))
            suffix = f" [{' | '.join(tags)}]" if tags else ""
            print(f"  - {row['id']}: {row['name']}{suffix}")

    if not any(buckets.values()):
        print("\nNo confirmed perishable or freezer items logged yet.")

    if ready_recipes:
        print("\n[Ready recipes]")
        for rec in ready_recipes:
            matches = rec["matching_use_soon"]
            hit_text = (
                f"uses {len(matches)} use-soon item(s): {', '.join(matches)}"
                if matches
                else "uses 0 logged use-soon items"
            )
            print(f"  - {rec['slug']} [{rec['status']}] ({hit_text})")
            print(f"      {rec['title']}")

    if buckets["quick"]:
        print(
            "\nNote: High-heat roasted or seared vegetables (with fat, salt, aged "
            "cheese, or lime) stand on their own without needing a meat centerpiece."
        )
    return 0


@_user_errors
def cmd_recipes(root: Path) -> int:
    _pantry_data, items_by_id = _load_pantry(root)
    recipes_dir = root / "recipes"
    invalid: list[str] = []
    for rpath in sorted(recipes_dir.glob("*.md")):
        errors, _summary = check_pantry.validate_recipe(rpath, items_by_id)
        fit = "VALID" if not errors else f"INVALID ({len(errors)} error(s))"
        try:
            meta, _body = check_pantry.parse_recipe_file(rpath)
        except Exception as exc:
            print(f"- {rpath.stem} [unreadable] -> INVALID (1 error(s))")
            print(f"    {exc}")
            invalid.append(rpath.stem)
            continue
        slug = meta.get("slug", rpath.stem)
        status = meta.get("status", "unknown")
        sauce_weight = meta.get("sauce_weight", "unknown")
        servings = meta.get("servings", "?")
        title = meta.get("title", "(missing title)")
        print(
            f"- {slug} [{status}] ({sauce_weight} sauce, {servings} servings) -> {fit}"
        )
        print(f"    {title}")
        exclusions = meta.get("exclusions")
        if isinstance(exclusions, list) and exclusions:
            print(f"    Exclusions: {', '.join(str(x) for x in exclusions)}")
        variants = meta.get("variants")
        if isinstance(variants, list) and variants:
            v_slugs = [
                str(v.get("slug", "?")) if isinstance(v, dict) else str(v)
                for v in variants
            ]
            print(f"    Variants: {', '.join(v_slugs)}")
        if errors:
            invalid.append(str(slug))
    if invalid:
        print(
            f"Error: {len(invalid)} recipe(s) failed validation: {', '.join(invalid)}",
            file=sys.stderr,
        )
        return 1
    return 0


def _format_qty(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.2f}".rstrip("0").rstrip(".")


@_user_errors
def cmd_show(
    root: Path,
    slug: str,
    *,
    servings: float | None,
    anchor: float | None,
    variant: str | None,
) -> int:
    if servings is not None and anchor is not None:
        raise PantryUserError("specify at most one of --servings or --anchor")
    if servings is not None and servings <= 0:
        raise PantryUserError(f"--servings must be a positive number, got {servings}")
    if anchor is not None and anchor <= 0:
        raise PantryUserError(f"--anchor must be a positive amount, got {anchor}")

    rpath = root / "recipes" / f"{slug}.md"
    if not rpath.is_file():
        print(f"Recipe not found: {rpath}", file=sys.stderr)
        return 1
    _pantry_data, items_by_id = _load_pantry(root)
    try:
        meta, body = check_pantry.parse_recipe_file(rpath)
    except FileNotFoundError:
        raise PantryUserError(f"recipe file not found: {rpath}") from None
    except ValueError as exc:
        raise PantryUserError(f"cannot read recipe {rpath.name}: {exc}") from None
    if variant is not None:
        available = [
            str(v.get("slug"))
            for v in meta.get("variants", [])
            if isinstance(v, dict) and v.get("slug")
        ]
        if variant not in available:
            raise PantryUserError(
                f"unknown variant {variant!r}; available: {', '.join(available) or 'none'}"
            )
    factor, scaled = check_pantry.scale_ingredients(
        meta,
        servings=servings,
        anchor_amount=anchor,
        variant_slug=variant,
    )
    eff_servings = float(meta["servings"]) * factor
    print(f"# {meta['title']}")
    print(
        f"Slug: {meta['slug']} | Status: {meta['status']} | "
        f"Servings: {_format_qty(eff_servings)} (scale x{_format_qty(factor)}) | "
        f"Sauce: {meta['sauce_weight']}"
    )
    if variant:
        v_obj = next(
            (v for v in meta.get("variants", []) if v.get("slug") == variant), None
        )
        if v_obj is None:
            raise PantryUserError(f"unknown variant {variant!r}")
        print(f"Active variant: {v_obj.get('title', variant)} ({variant})")
        print(f"  {v_obj.get('summary', '')}")

    sections = check_pantry.parse_markdown_sections(body)
    trailing_sections: list[tuple[str, str]] = []
    for heading, content in sections:
        if heading.lower() == "reference quantities":
            continue
        if heading.lower() == "tasting log":
            trailing_sections.append((heading, content))
            continue
        print(f"\n## {heading}\n")
        print(content)

    print(
        f"\n## Reference quantities "
        f"({_format_qty(eff_servings)} servings, scale x{_format_qty(factor)})\n"
    )
    for ing in scaled:
        item = items_by_id.get(ing["id"], {})
        opt = " [optional]" if ing.get("optional") else ""
        status = item.get("status", "unknown")
        name = item.get("name", ing["id"])
        print(
            f"  - {_format_qty(ing['scaled_amount'])} {ing['unit']} {name} "
            f"[{status}]{opt}"
        )
        # A variant swap changes the id but leaves the base ingredient's note in
        # place, which would describe the wrong ingredient under the new name.
        note = ing.get("note")
        if ing.get("swapped_by_variant"):
            note = item.get("notes") or note
        if note:
            print(f"      {note}")

    for heading, content in trailing_sections:
        print(f"\n## {heading}\n")
        print(content)
    return 0


def cmd_format(root: Path) -> int:
    ruff_bin = shutil.which("ruff")
    if not ruff_bin:
        print("ruff not found on PATH", file=sys.stderr)
        return 1
    for cmd in (
        [ruff_bin, "format", "--config", "ruff.toml", "scripts"],
        [ruff_bin, "check", "--fix", "--config", "ruff.toml", "scripts"],
    ):
        proc = subprocess.run(cmd, cwd=root, check=False)
        if proc.returncode != 0:
            return proc.returncode
    return 0


@_user_errors
def cmd_init(root: Path, *, force: bool) -> int:
    """Write a starter pantry so a new kitchen is not stuck with the maintainer's."""
    target = root / "data" / "pantry.json"
    replaced = target.exists()
    if replaced and not force:
        raise PantryUserError(
            f"{target} already exists; pass --force to replace it with a starter pantry"
        )
    starter = root / STARTER_PANTRY
    if not starter.is_file():
        raise PantryUserError(f"starter pantry missing: {starter}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(starter, target)
    print(f"Wrote starter pantry to {target}")
    print(
        "Set each status to what your shelves actually hold, then run `just pantry-check`."
    )
    if replaced:
        print(
            "Note: recipes under recipes/ were written against the pantry you just "
            "replaced, so they may no longer validate. Delete or adapt the ones you "
            "do not want before relying on `just pantry-check`."
        )
    return 0


@_user_errors
def cmd_new_recipe(root: Path, slug: str, *, title: str | None) -> int:
    """Write a valid starter recipe so a new author need not memorize the schema."""
    if not SLUG_RE.fullmatch(slug):
        raise PantryUserError(
            "slug must be lowercase kebab-case (letters, digits, single hyphens), "
            f"got {slug!r}"
        )
    target = root / "recipes" / f"{slug}.md"
    if target.exists():
        raise PantryUserError(f"{target} already exists")
    template_path = root / RECIPE_TEMPLATE
    if not template_path.is_file():
        raise PantryUserError(f"recipe template missing: {template_path}")
    resolved_title = title or slug.replace("-", " ").title()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        template_path.read_text(encoding="utf-8").format(
            slug=slug, title=resolved_title
        ),
        encoding="utf-8",
    )
    print(f"Wrote starter recipe to {target}")
    print(
        "Rewrite the Cook narrative and reference quantities, then run `just pantry-check`."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    if not args_list:
        print(COMMANDS_HELP)
        return 0

    parser = argparse.ArgumentParser(prog="pantry.py")
    parser.add_argument("--version", action="version", version=f"pantry {__version__}")
    parser.add_argument("--root", type=Path, default=ROOT)
    sub = parser.add_subparsers(dest="command")

    p_qual = sub.add_parser("quality")
    p_qual.add_argument("--skip-ruff", action="store_true")
    p_qual.add_argument("--skip-tests", action="store_true")

    sub.add_parser("check")
    sub.add_parser("test-fast")
    sub.add_parser("test-complete")
    sub.add_parser("format")

    p_init = sub.add_parser("init")
    p_init.add_argument("--force", action="store_true")

    p_new = sub.add_parser("new-recipe")
    p_new.add_argument("slug")
    p_new.add_argument("--title", default=None)

    p_inv = sub.add_parser("inventory")
    p_inv.add_argument(
        "--status",
        choices=sorted(check_pantry.VALID_ITEM_STATUSES),
        default=None,
    )

    p_use = sub.add_parser("use-soon")
    p_use.add_argument("--as-of", default=None)
    p_use.add_argument("--json", action="store_true")

    sub.add_parser("recipes")

    p_show = sub.add_parser("show")
    p_show.add_argument("slug")
    p_show.add_argument("--servings", type=float, default=None)
    p_show.add_argument("--anchor", type=float, default=None)
    p_show.add_argument("--variant", type=str, default=None)

    ns = parser.parse_args(args_list)
    root = ns.root.resolve()

    if ns.command == "quality":
        passed, checks, report_path = check_quality.run_quality(
            root,
            skip_ruff=ns.skip_ruff,
            skip_tests=ns.skip_tests,
        )
        for item in checks:
            mark = "PASS" if item["passed"] else "FAIL"
            print(f"[{mark}] {item['name']}: {item['detail']}")
        if report_path is not None:
            print(f"Receipt: {report_path}")
        return 0 if passed else 1

    if ns.command == "check":
        passed, checks, report_path = check_pantry.run_pantry_check(root)
        for item in checks:
            mark = "PASS" if item["passed"] else "FAIL"
            print(f"[{mark}] {item['name']}: {item['detail']}")
        if report_path is not None:
            print(f"Receipt: {report_path}")
        return 0 if passed else 1

    if ns.command == "test-fast":
        return _run_pytest_tier(root, "test-fast", "not complete")

    if ns.command == "test-complete":
        return _run_pytest_tier(root, "test-complete", "complete")

    if ns.command == "format":
        return cmd_format(root)

    if ns.command == "init":
        return cmd_init(root, force=ns.force)

    if ns.command == "new-recipe":
        return cmd_new_recipe(root, ns.slug, title=ns.title)

    if ns.command == "inventory":
        return cmd_inventory(root, ns.status)

    if ns.command == "use-soon":
        return cmd_use_soon(root, as_of=ns.as_of, as_json=ns.json)

    if ns.command == "recipes":
        return cmd_recipes(root)

    if ns.command == "show":
        return cmd_show(
            root,
            ns.slug,
            servings=ns.servings,
            anchor=ns.anchor,
            variant=ns.variant,
        )

    print(COMMANDS_HELP)
    return 0


if __name__ == "__main__":
    sys.exit(main())

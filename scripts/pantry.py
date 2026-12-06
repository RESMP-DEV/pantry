"""Single command dispatcher and kitchen renderer for pantry."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

if __package__:
    from . import check_pantry, check_quality, receipts
else:
    import check_pantry
    import check_quality
    import receipts

ROOT = Path(__file__).resolve().parents[1]

COMMANDS_HELP = """pantry dispatcher commands:
  quality        Run repository hygiene, Ruff lint/format, and fast unit checks
  check          Validate data/pantry.json and all recipes/*.md contracts
  test-fast      Run fast offline pytest tier (<5s) and write receipt
  test-complete  Run complete subprocess/end-to-end pytest tier and write receipt
  format         Format scripts/ with Ruff
  inventory      Show pantry stock grouped by status
  recipes        List recipes and pantry readiness
  show <slug>    Render and optionally scale a recipe for kitchen use
"""


def _run_pytest_tier(root: Path, mode: str, marker_expr: str) -> int:
    receipts.unlink_stale_receipt(root, mode)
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
            }
        ],
        passed=passed,
    )
    print(f"Receipt: {report_path}")
    return 0 if passed else 1


def cmd_inventory(root: Path, status_filter: str | None) -> int:
    data = check_pantry.load_pantry(root)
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


def cmd_recipes(root: Path) -> int:
    pantry_data = check_pantry.load_pantry(root)
    _, items_by_id = check_pantry.validate_pantry_data(pantry_data)
    recipes_dir = root / "recipes"
    for rpath in sorted(recipes_dir.glob("*.md")):
        errors, summary = check_pantry.validate_recipe(rpath, items_by_id)
        meta, _ = check_pantry.parse_recipe_file(rpath)
        fit = "VALID" if not errors else f"INVALID ({len(errors)} error(s))"
        print(
            f"- {meta['slug']} [{meta['status']}] ({meta['sauce_weight']} sauce, "
            f"{meta['servings']} servings) -> {fit}"
        )
        print(f"    {meta['title']}")
        if meta.get("exclusions"):
            print(f"    Exclusions: {', '.join(meta['exclusions'])}")
        if meta.get("variants"):
            v_slugs = [v["slug"] for v in meta["variants"]]
            print(f"    Variants: {', '.join(v_slugs)}")
    return 0


def _format_qty(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.2f}".rstrip("0").rstrip(".")


def cmd_show(
    root: Path,
    slug: str,
    *,
    servings: float | None,
    anchor: float | None,
    variant: str | None,
) -> int:
    rpath = root / "recipes" / f"{slug}.md"
    if not rpath.is_file():
        print(f"Recipe not found: {rpath}", file=sys.stderr)
        return 1
    pantry_data = check_pantry.load_pantry(root)
    _, items_by_id = check_pantry.validate_pantry_data(pantry_data)
    meta, body = check_pantry.parse_recipe_file(rpath)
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
        v_obj = next(v for v in meta.get("variants", []) if v["slug"] == variant)
        print(f"Active variant: {v_obj['title']} ({variant})")
        print(f"  {v_obj['summary']}")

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
        if ing.get("note"):
            print(f"      {ing['note']}")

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


def main(argv: list[str] | None = None) -> int:
    args_list = list(sys.argv[1:] if argv is None else argv)
    if not args_list:
        print(COMMANDS_HELP)
        return 0

    parser = argparse.ArgumentParser(prog="pantry.py")
    parser.add_argument("--root", type=Path, default=ROOT)
    sub = parser.add_subparsers(dest="command")

    p_qual = sub.add_parser("quality")
    p_qual.add_argument("--skip-ruff", action="store_true")
    p_qual.add_argument("--skip-tests", action="store_true")

    sub.add_parser("check")
    sub.add_parser("test-fast")
    sub.add_parser("test-complete")
    sub.add_parser("format")

    p_inv = sub.add_parser("inventory")
    p_inv.add_argument(
        "--status",
        choices=sorted(check_pantry.VALID_ITEM_STATUSES),
        default=None,
    )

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

    if ns.command == "inventory":
        return cmd_inventory(root, ns.status)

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

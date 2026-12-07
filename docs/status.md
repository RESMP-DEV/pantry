# Status

Sole status owner for `pantry`. Software status uses `proposed`, `implemented`, `exercised`, and `measured`. Recipe status uses `proposed`, `cooked`, and `tuned`. Claims below link their verification evidence and note what remains unverified. Recipe rows are exempt from the machine-receipt link: a recipe's evidence is a dated tasting log, not a test run.

## Components

| Component | Status | Evidence | Remaining / non-claims |
| --- | --- | --- | --- |
| Repository scaffold and hygiene gate (`scripts/check_quality.py`) | exercised | [evidence/initial-standup.json](../evidence/initial-standup.json) | Mechanical checks verify layout, symlink, Ruff lint/format, and unit tests; they do not evaluate prose quality or culinary balance |
| Pantry inventory and recipe validator (`scripts/check_pantry.py`) | exercised | [evidence/2026-12-07-freshness-and-use-soon.json](../evidence/2026-12-07-freshness-and-use-soon.json) | Validates schema (including optional `purchased_at`, `perishability`, and `quantity_note` freshness fields), ingredient IDs, exclusion rules, and scaling sanity; does not verify real kitchen stock levels |
| CLI dispatcher and recipe scaler (`scripts/pantry.py`, `justfile`) | exercised | [evidence/2026-12-07-freshness-and-use-soon.json](../evidence/2026-12-07-freshness-and-use-soon.json) | Subprocess tests exercise `quality`, `check`, `inventory`, `use-soon`, `recipes`, and `show`; `init` and `new-recipe` write starter files with overwrite guards and are unit-tested, including a test that `init` plus `new-recipe` passes `pantry-check`; no interactive TUI implemented |
| Open-source release documentation (`README.md`, `LICENSE`, `CONTRIBUTING.md`, `CHANGELOG.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `.github/`) | implemented | [evidence/2026-12-06-carbonara-rebuild-and-release-docs.json](../evidence/2026-12-06-carbonara-rebuild-and-release-docs.json) | README, MIT license, contribution guide, changelog, security policy, conduct policy, and issue/PR templates exist, and `scripts/check_quality.py` now fails if `LICENSE`, `CHANGELOG.md`, `SECURITY.md`, or `CODE_OF_CONDUCT.md` disappears; this does not prove an outside contributor can follow them; the repository is public, MIT licensed, and released at v0.1.0 |

## Recipes

| Recipe | Status | Pantry fit | Notes |
| --- | --- | --- | --- |
| [cremini-yolk-glaze-pasta](../recipes/cremini-yolk-glaze-pasta.md) | proposed | Ready with confirmed stock (cremini, pasta shapes & spaghetti, eggs, beef tallow, garlic, black pepper, olive oil) plus assumed staples (Pecorino Romano, cured pork or Chinese sausage, fresh citrus lime/lemon, walnuts, kosher salt); dry white wine optional (`explicitly_absent` in pantry); heavy cream, tomatoes, and pesto excluded | Cook #1 on 2026-12-05 was exceptionally good but read as half a flavor profile: no meat and no real acid, while the nutty axis was already strong but only half-built. Rebuilt 2026-12-06 as a carbonara-style dish with a flexible cured-pork family (Chinese sausage is a first-class option and bacon is not assumed), fresh citrus (lime or lemon) at plating, optional dry white wine deglaze when open (otherwise pasta water), and toasted walnuts as the kernel half of the nutty aspect. Un-cooked since revision, so status stays `proposed` until cook #2. |

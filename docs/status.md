# Status

Sole status owner for `pantry`. Software status uses `proposed`, `implemented`, `exercised`, and `measured`. Recipe status uses `proposed`, `cooked`, and `tuned`. Claims below link their verification evidence and note what remains unverified. Recipe rows are exempt from the machine-receipt link: a recipe's evidence is a dated tasting log, not a test run.

## Components

| Component | Status | Evidence | Remaining / non-claims |
| --- | --- | --- | --- |
| Repository scaffold and hygiene gate (`scripts/check_quality.py`) | exercised | [evidence/initial-standup.json](../evidence/initial-standup.json) | Mechanical checks verify layout, symlink, Ruff lint/format, and unit tests; they do not evaluate prose quality or culinary balance |
| Pantry inventory and recipe validator (`scripts/check_pantry.py`) | exercised | [evidence/initial-standup.json](../evidence/initial-standup.json) | Validates schema, ingredient IDs, exclusion rules, and scaling sanity; does not verify real kitchen stock levels |
| CLI dispatcher and recipe scaler (`scripts/pantry.py`, `justfile`) | exercised | [evidence/initial-standup.json](../evidence/initial-standup.json) | Subprocess tests exercise `quality`, `check`, `inventory`, `recipes`, and `show`; no interactive TUI or stock-mutation verb implemented |

## Recipes

| Recipe | Status | Pantry fit | Notes |
| --- | --- | --- | --- |
| [cremini-yolk-glaze-pasta](../recipes/cremini-yolk-glaze-pasta.md) | cooked | Ready with confirmed stock (cremini, pasta, eggs, real Parmigiano-Reggiano, beef tallow, garlic, black pepper, olive oil) plus `assumed_staple` kosher salt and optional acid brightener; pesto permanently excluded | Live cook #1 completed on 2026-12-05 (pre-taste stove log recorded: pesto confirmed a mismatch, beef tallow load-bearing, cremini deeply nutty, deglazing top-tier, Parmigiano added early on zero-sizzle heat before yolks, active carbonara-level effort); final palate notes pending |

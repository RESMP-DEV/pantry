<!-- openrabbit:review-template v1 -->
# Review rules for RESMP-DEV/pantry

## What matters

- pantry is a personal inventory and recipe library: `data/pantry.json` is the single source of ingredient identity, and every recipe is one canonical Markdown file under `recipes/`.
- Ingredient IDs are stable and snake_case because recipes refer to them; an `exclusions` entry is a hard rule the checker enforces everywhere in that recipe.
- Pantry Flow Notation: measurement-free `## Cook` prose at the top, `## Reference quantities` at the bottom, `+++` TOML frontmatter, and no duplicate JSON twin per recipe.
- `docs/architecture.md` is the single plan and `docs/status.md` the single status owner; no parallel roadmap or component summary.
- A recipe is `proposed` until a real kitchen run and tasting log exist; `tuned` means cooked again and confirmed.

## Blocking

- A change that makes `CLAUDE.md` anything other than a relative symlink to `AGENTS.md`, or adds a second instruction, roadmap, or status file.
- A change that adds a workflow file under `.github/workflows/`.
- A change that adds an external runtime dependency to `scripts/pantry.py`, `scripts/check_quality.py`, or `scripts/check_pantry.py`.
- A change to `data/pantry.json` that changes or removes an `id` recipes refer to.
- A change that adds a recipe whose ingredient IDs do not resolve in `data/pantry.json`, or that includes an item listed in its own `exclusions`.

## Accepted

- A recipe-content-only change (prose, quantities, a variant, a tasting note) needs a passing `just pantry-check`, not a fresh receipt.
- `data/pantry.json` is the maintainer's real inventory; after `just init --force` the shipped recipes do not validate against the starter pantry by design.
- Culinary prose is never machine-gated; the checkers police structure and ingredient IDs only.
- Recipe rows in `docs/status.md` carry no machine-receipt link; a recipe's evidence is a dated tasting log.

## Severity calibration

- **critical:** Data loss, a credential or private data leaking, a guard bypassed.
- **high:** A contract the repository depends on is broken.
- **medium:** A real gap that does not break the contract: a missing test, a missing co-change.
- **low:** Clarity and maintainability with no behavioral defect.

## Verification

- `just quality` passes on the change, with its exit code in the PR body.
- `just pantry-check` passes on the change.
- `just test-fast` and `just test-complete` pass for `scripts/`, `justfile`, or configuration changes.

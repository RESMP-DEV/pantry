# Architecture and plan

This is the single canonical plan for `pantry`. [docs/status.md](status.md) owns what is implemented, exercised, or kitchen-tested, and [evidence/](../evidence/) owns durable sanitized receipts.

## Philosophy and priority ordering

`pantry` exists to make cooking from real on-hand ingredients repeatable, honest, and easy to iterate on. Priority order is strict:

1. **Culinary clarity and accuracy**: exact ratios, thermal technique, and honest separation between proposed ideas and cooked/tuned recipes come first.
2. **Single-source pantry integrity**: one canonical pantry file (`data/pantry.json`) and one canonical file per recipe (`recipes/<slug>.md`) with machine-checked cross-references so recipes never drift from stocked ingredients or explicit exclusions.
3. **Low-friction kitchen ergonomics**: fast terminal lookup, scaling by servings or anchor amount (`--anchor`), everyday kitchen units (no grams for savory cooking), and zero third-party runtime dependencies.
4. **Future tooling restraint**: no web UI, database server, or external API integration until the local text-and-CLI loop proves insufficient.

## Ownership table

| Concern | Canonical owner | Boundary |
| --- | --- | --- |
| Pantry state and ingredient metadata | `data/pantry.json` | Owns canonical ingredient IDs, categories, stock status (`confirmed_on_hand`, `reserve`, `assumed_staple`, `explicitly_absent`), optional freshness metadata (`purchased_at`, `perishability`, `quantity_note`), and notes |
| Recipe specifications and technique | `recipes/<slug>.md` | One file per recipe; `+++` TOML frontmatter owns structured metadata, ingredients, exclusions, and status; Markdown body uses Pantry Flow Notation (one uninterrupted measurement-free `## Cook` block first, `## Reference quantities` at the bottom for recreation, and `## Tasting log`) |
| Command dispatch and kitchen rendering | `scripts/pantry.py` | Thin CLI invoked by `justfile`; handles `quality`, `check`, `test-fast`, `test-complete`, `format`, `inventory`, `use-soon`, `recipes`, and `show` |
| Repository hygiene verification | `scripts/check_quality.py` | Verifies `CLAUDE.md` symlink, canonical docs and the `LICENSE` file, `.gitignore` invariants, absence of `.github/workflows`, Ruff lint/format, and fast unit tests |
| Pantry and recipe domain verification | `scripts/check_pantry.py` | Verifies JSON/TOML schemas, ingredient ID resolution, exclusion conflicts, scaling math sanity, and stock-coverage diagnostics |
| Current implementation and recipe status | `docs/status.md` | Sole status table linking code, tests, and evidence receipts |

## Open choices

| Topic | Current position | Decision gate |
| --- | --- | --- |
| Pantry stock updates | Hand-edited JSON in `data/pantry.json` | Add an `inventory set` CLI subcommand only after at least three real stock-update edits feel tedious |
| Recipe notation | Pantry Flow Notation: continuous measurement-free `## Cook` prose split into 2 to 3 natural stage paragraphs (prep/par-cook, sauce/sear base, and finish) with `## Reference quantities` cited at the bottom for recreation | Keep this notation for all savory recipes; only allow inline weights in a future baking/pastry category if one is added |
| Recipe scaling units | Everyday US kitchen units (`oz`, `cup`, `tbsp`, `tsp`, `clove`, `yolk`) in frontmatter and bottom reference quantities; zero inline measurements inside `## Cook` | Introduce gram weights only for baking/pastry recipes if a baking category is added later |
| Variant representation | Variants documented inside the flagship recipe file and declared as structured `variants` entries in frontmatter | Split a variant into its own `recipes/<slug>.md` only once it diverges in base technique or pantry set enough to deserve independent scaling |
| Nutritional or macro tracking | Out of scope | Do not add nutrition tables unless explicitly requested for a meal-planning milestone |

## Chronological work log

### 2026-12-05: Initial Lapis stand-up and cremini pasta build

- Created `pantry` on the Lapis repository structure with `AGENTS.md`, relative `CLAUDE.md` symlink, single plan (`docs/architecture.md`), single status owner (`docs/status.md`), procedure file (`CONTRIBUTING.md`), thin `justfile`, dispatcher (`scripts/pantry.py`), domain checkers (`scripts/check_quality.py`, `scripts/check_pantry.py`), and two-tier tests (`scripts/tests/`).
- Seeded `data/pantry.json` from the user's current pantry snapshot: cremini mushrooms, dried morels (reserve), pasta shapes, animal and plant fats, eggs, Costco (Kirkland Signature) basil pesto, basic dry-pantry staples marked `assumed_staple`, and explicit absences (`heavy_cream`, `tomatoes`, `bacon`).
- Authored `recipes/cremini-yolk-glaze-pasta.md` (status: `proposed`) with the flagship brown-butter/animal-fat seared cremini + starchy egg-yolk glaze + restrained pesto-oil accent, plus two structured variants: dried-morel umami upgrade and crisp-pan angel hair variation.

### 2026-12-05: Real Parmigiano-Reggiano, beef tallow, everyday kitchen units, and one-pot Dutch oven workflow

- Confirmed real block Parmigiano-Reggiano (`parmigiano_reggiano`), `beef_tallow`, `garlic`, and `black_pepper` as `confirmed_on_hand` in `data/pantry.json`.
- Replaced gram measurements across `data/pantry.json` and `recipes/cremini-yolk-glaze-pasta.md` with everyday kitchen units (`oz`, `cup`, `tbsp`, `tsp`, `clove`, `yolk`) and visual cues, and made the CLI anchor flag unit-agnostic (`--anchor`).
- Reworked `recipes/cremini-yolk-glaze-pasta.md` around a one-pot small-to-medium Dutch oven workflow (par-boil pasta 2 minutes early, dry-start cremini in the emptied pot, sear in beef tallow, bloom pepper and off-burner garlic, deglaze-quench, and use the drained pasta as a thermal sink to protect the Parmigiano-yolk crema from cast-iron residual heat), keeping Costco pesto as an optional finishing accent and flipping angel hair to a reverse-order variant.

### 2026-12-05: Pantry Flow Notation standard

- Established Pantry Flow Notation as the canonical recipe format across `AGENTS.md`, `CONTRIBUTING.md`, `docs/architecture.md`, `scripts/check_pantry.py`, and `scripts/pantry.py`: one cohesive, uninterrupted, measurement-free `## Cook` block at the top capturing full step flow, timing (such as pulling pasta 2 minutes before al dente), sensory cues, and hot-vs-cool stovetop surface juggling, with `## Reference quantities` placed at the bottom for anyone recreating the dish later.
- Updated `scripts/check_pantry.py` to enforce the `## Cook` single-block measurement-free rule and bottom `## Reference quantities` placement mechanically, and updated `scripts/pantry.py show` to print the cook narrative before scaled reference quantities.
- Refined `## Cook` in `recipes/cremini-yolk-glaze-pasta.md` into three clean stage paragraphs: (1) compact salted water, prep, 2-minutes-before-al-dente par-boil, and reserving starchy water; (2) returning the empty Dutch oven to the heat (keeping starchy water at hand), dry-starting cremini, tallow sear, pepper, off-burner garlic, and deglaze sauce base; and (3) re-adding the resting pasta for the off-burner Parmigiano-yolk finish.

### 2026-12-05: Pesto removed, freestyle posture and gate exemptions adopted

- Removed `costco_pesto` from `recipes/cremini-yolk-glaze-pasta.md` entirely: the optional ingredient block, the plating accent, the `integrated-sage-glaze` variant, and its reference-quantity line are gone, and `costco_pesto` now sits in the recipe `exclusions` so `scripts/check_pantry.py` rejects a future reintroduction as a required ingredient. Brightness now comes from the already-listed optional `acid_brightener` at the deglaze and at plating; `data/pantry.json` is unchanged because the jar is still on hand and still tracked as inventory.
- Adopted an explicit freestyle posture in `AGENTS.md`: this repo keeps the checks that carry real information (single instruction authority, stdlib-only runtime, ingredient-ID resolution, exclusion parity, Pantry Flow Notation shape, no workflows) and relaxes the ceremony that costs more than it returns here (per-agent worktrees, per-run receipts for recipe-content-only edits, split-before-read and mid-session ledger gating).
- Added `.agent-exemptions.json` at the repo root and recorded two ingredient-handling rules in `AGENTS.md`: standard ingredients need no baseline documentation before use, combination suggestions assume plausible on-hand stock rather than being refused on a stock-status technicality, and a scarce or handmade ingredient is never spent as a minor filler. The pesto decision is the worked example.

### 2026-12-05: Live cook #1 findings for cremini-yolk-glaze-pasta

- Promoted `recipes/cremini-yolk-glaze-pasta.md` from `proposed` to `cooked` based on live stovetop execution (pre-taste log recorded; final palate notes pending).
- Confirmed pesto is a hard mismatch with the savory building blocks (not just an optional jar-waste concern); `costco_pesto` stays permanently excluded.
- Updated `## Cook` and `## Tasting log` with empirical stovetop findings: dry-started tallow-seared cremini get deeply nutty; beef tallow (or another real animal fat) is load-bearing for punch; scooping a generous serving bowl of starchy pasta water (stray pasta pieces included) powers both top-tier deglazing and adding real Parmigiano-Reggiano surprisingly early (zero sizzle, low/off heat) to form the sauce base before folding in the egg yolks; calibrated effort honestly as active carbonara-level cooking rather than a quick weeknight pot.
- 2026-12-05 (post-taste): Cook #1 rated exceptionally good; switched `cremini-yolk-glaze-pasta` cheese baseline to `pecorino_romano` (better carbonara-like flavor and lower cost than Parmigiano-Reggiano) and updated salting guidance to salt earlier (including optionally the reserved pasta-water bowl) plus careful small-increment post-cooking salting.

### 2026-12-06: Tooling defects repaired, measurement rule made semantic, receipts made honest

- Repaired five verification defects across `scripts/receipts.py`, `scripts/check_quality.py`, and `scripts/pantry.py`: the test-tier receipt names the interpreter that actually ran pytest instead of the dispatcher's, the quality receipt unlink moved inside the guarded region so an unlink failure writes a failure receipt instead of leaving a stale PASS on disk, the quality scope is derived from the checks that ran rather than a static constant, `just recipes` exits non-zero when a recipe is invalid, and the five kitchen verbs print one error line instead of a traceback.
- Replaced the abbreviation-only inline-measurement ban in `scripts/check_pantry.py` with an ingredient-scoped quantity check: abbreviated and spelled-out units are both caught when they govern a pantry ingredient, while water volume, pan size, temperature, and time are permitted because no ingredient governs them. The documented two-to-three Cook paragraph rule is now enforced, and exclusion parity applies to optional ingredients, closing the loophole where an optional ingredient could also appear in exclusions.
- Stopped the complete-tier subprocess test from overwriting this repository's own receipts by running it against a throwaway copy of the tree; two other complete-tier tests still refresh accurate receipts in place, which is acceptable because the receipts they write describe the run that actually happened.
- Verification: 54 tests (42 fast, 12 complete); `just quality`, `just test-fast`, `just test-complete`, and `just pantry-check` all exit 0. Evidence: `evidence/2026-12-06-tooling-defect-repairs.json`.

### 2026-12-06: Cook #1 post-action review, carbonara-style rebuild, and open-source release documentation

- The post-action review of cook #1 found the bowl was half a flavor profile: nothing supplied a meat and nothing supplied real acidity. Soy sauce was rejected as the fix because umami was not the missing axis; the missing axes were pork and acid.
- The nutty axis was never missing. The dry-started tallow-seared cremini give a deep roasted nuttiness that is the best thing in the bowl, but that is only half of a nutty aspect. An earlier draft of this record wrongly claimed the mushrooms did not read as nutty; that claim was withdrawn, and the recipe now names both halves instead.
- Rebuilt `recipes/cremini-yolk-glaze-pasta.md` as a carbonara-style dish: crisp cured pork as the meat, salt-smoke anchor, and sear fat; a required dry white wine deglaze plus fresh lemon at plating; and toasted walnuts as the kernel half of the nutty aspect. Beef tallow dropped from 1.5 tbsp to 1 tbsp now that the rendered pork carries part of the fat load, and `sauce_weight` moved from `light` to `medium`.
- The meat is deliberately a family, not one cut. The `bacon` item was replaced by `cured_pork`, whose name and notes cover Chinese sausage (lap cheong) as a first-class option and the usual buy, guanciale or pancetta as the carbonara-canonical choice, and bacon as a working but not-usually-bought option. Bacon is not assumed anywhere in the recipe.
- Split the generic `acid_brightener` item into concrete `dry_white_wine` and `lemon` items, added `walnuts` and `spaghetti_pasta`, and added a `spaghetti-carbonara-style` variant beside the existing reverse-order angel hair variant. The dried-morel variant was renamed from "No-Bacon Umami Upgrade" to "Dried-Morel Depth Boost" and now states that it adds depth without standing in for the cured pork.
- Returned the recipe to `proposed`, because the revised ingredient set and technique are un-cooked; the cook #1 log stays as history. The CLI test that hard-coded `[cooked]` now derives the status from the recipe frontmatter, and a new fast test pins the meat and brightener as required ingredients so a later edit cannot quietly demote them.
- Open-source release documentation: added `LICENSE` (MIT), rewrote `README.md` as an external entry point covering requirements, stock-state semantics, a minimal recipe example, and the local verification commands, and extended `CONTRIBUTING.md` with contribution paths and a recipe-honesty section. `scripts/check_quality.py` now requires `LICENSE` so a fork cannot silently lose its license.

### 2026-12-06: Open-source release packaging

- Assessed release readiness against the live GitHub state rather than the local tree: `origin/main` is at `ed55f8d`, ten commits behind local `main`, so GitHub has never seen the `LICENSE` and reports `licenseInfo: null`. The tracked content is publishable as it stands: 28 tracked files, 924K of history, no machine-local home path used as a path anywhere in the tree, because the only matches for that pattern are the quoted search patterns these audit notes record, no secret-shaped string, and no `.github` directory ever committed, and a largest file of 28K. History needs no rewrite.
- Added `CHANGELOG.md` (Keep a Changelog 1.1.0, a single `Unreleased` section, and an explicit note that no tag exists yet), `SECURITY.md` (scope limited to the local-only threat model: a checker that passes what it should reject, a receipt that claims a check that did not run, and a fork that loses its license), and `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1 with an honest enforcement path, because this repository has no private conduct channel yet).
- Added `.github/ISSUE_TEMPLATE/bug_report.md`, `.github/ISSUE_TEMPLATE/feature_request.md`, and `.github/PULL_REQUEST_TEMPLATE.md`. These are content, not automation, so they do not touch the no-workflows rule.
- `scripts/check_quality.py` now requires `CHANGELOG.md`, `SECURITY.md`, and `CODE_OF_CONDUCT.md` alongside `LICENSE`.
- Added a Releases section to `README.md` documenting the local release procedure and stating that publishing is a separate decision, not a checklist step.
- Set repository topics (`pantry`, `recipes`, `recipe-manager`, `inventory`, `cli`, `python`) on GitHub.
- Private vulnerability reporting could not be enabled: the endpoint returns 404 because the active `gh` token lacks the `security_events` scope. `SECURITY.md` states this instead of claiming a channel that does not exist.

### 2026-12-06: Making the repository usable by someone other than the maintainer

- Corrected the framing of the release audit. History hygiene was never the real gap for this repository; the tracked content is publishable and needs no rewrite. The actual gap is usability: a fork inherited the maintainer's 21-item inventory and had no way to start a kitchen of its own or to write a recipe without memorizing the frontmatter schema.
- Added `data/pantry.starter.json`, a generic 10-item pantry whose only statuses are `assumed_staple`, so a new user has something that validates before they have edited anything.
- Added `data/recipe_template.md`, a complete recipe with valid `+++` frontmatter, two Cook paragraphs, reference quantities, and an empty tasting log, parameterised only by `{slug}` and `{title}`.
- Added `init` and `new-recipe` verbs to `scripts/pantry.py` with `just` targets. `init` copies the starter over `data/pantry.json` and refuses to overwrite without `--force`, so a user cannot destroy their own inventory by accident. `new-recipe` validates the slug as lowercase kebab-case, refuses to overwrite, and formats the template.
- Seven new fast tests cover both verbs, including the acceptance path that matters: `init` followed by `new-recipe` produces a repository that passes `pantry-check` without any further edits.
- Reworked the README start-here path so `just init` is the first command a new user runs, and documented `new-recipe` ahead of the hand-written recipe example.

### 2026-12-06: Trimming the slop and adding release plumbing

- Cut the duplication an outside reader hits first. README lost the hand-written recipe example that duplicated `data/recipe_template.md` and a repeated `init` clause, 37 lines overall, and gained a release step that bumps `__version__` so the tag and the code cannot drift apart.
- Condensed `CODE_OF_CONDUCT.md` from 134 lines of Contributor Covenant boilerplate to a 25-line statement adapted from it, because the boilerplate carried no information for a project this size.
- Added `__version__` and a `--version` flag with a test pinning the printed string, because a release needs a version the code can report.
- Fixed a documentation bug that the fresh-clone test exposed: the quick start listed `just init`, which errors on a fresh clone because `data/pantry.json` already exists. The quick start is now the works-out-of-the-box path and the fork path is pointed at "Make it yours".
- Verified against a genuine `git clone` rather than the working tree. All 11 documented commands exit 0, including `--version`, `just quality`, `just pantry-check`, `just test-fast`, and `just test-complete`, with `--version` printing `pantry 0.1.0`.

### 2026-12-06: Public flip

- Flipped `RESMP-DEV/pantry` from private to public with `gh repo edit --visibility public --accept-visibility-change-consequences`, then confirmed the change against the live API: `visibility: PUBLIC`, `isPrivate: false`, `licenseInfo.key: mit`, issues enabled.
- Confirmed unauthenticated reachability without `curl`, using `aria2c --dry-run=true` against both the raw `README.md` and the `v0.1.0` source tarball.
- Enabled private vulnerability reporting. The earlier 404 was the public-repository requirement, not only the missing `security_events` scope, because the same token succeeded immediately after the flip: the endpoint now returns `{"enabled": true}`.
- Right-sized `SECURITY.md` to the actual surface. There is no network listener, no authentication, and no third-party runtime dependency, so the realistic defects are correctness and honesty bugs (a checker that passes what it should reject, a receipt that claims a check that did not run, a fork that loses its license) rather than vulnerabilities. The private advisory channel is documented as available but is not the expected path.
- Updated every place that asserted the repository was private: `AGENTS.md`, the README release section, and the `docs/status.md` release-documentation row.

### 2026-12-07: Pantry stock realignment (`dry_white_wine` absent, lime/lemon interchangeable) and lamb kitchen notes

- Moved `dry_white_wine` from `assumed_staple` to `explicitly_absent` in `data/pantry.json` and made it optional in `recipes/cremini-yolk-glaze-pasta.md` (relying on starchy pasta water by default, matching the live cook #1 deglaze), updating `scripts/tests/test_check_pantry.py` (`test_live_recipe_requires_the_meat_and_the_brightener`) and `docs/status.md`.
- Updated `lemon` in `data/pantry.json` to `Fresh citrus (limes or lemons)` (limes usually on hand, largely interchangeable with lemons) and updated `recipes/cremini-yolk-glaze-pasta.md` accordingly.
- Added `docs/kitchen-notes.md` (sanctioned non-authority notebook) recording Costco Fountain Valley lamb pricing, yield math, active-cook vs. braising trade-offs, and lime/fruity flavor direction.
- Added `low_sodium_soy_sauce` (`assumed_staple`) and `carrots` (`explicitly_absent`) to `data/pantry.json`, and documented the no-carrots and avoid-bulk-fresh-vegetables rules in `docs/kitchen-notes.md` for spontaneous meat-stew cooking.
- Added optional per-item freshness metadata (`purchased_at`, `perishability`, `quantity_note`) validated in `scripts/check_pantry.py`, the pull-based `just use-soon` command (`scripts/pantry.py use-soon [--as-of YYYY-MM-DD] [--json]`) ordering perishables oldest-first against ready recipes, and the Costco Same-Day receipt-intake procedure in `AGENTS.md`. Evidence: `evidence/2026-12-07-freshness-and-use-soon.json`.

## Contracts to preserve

- `AGENTS.md` is the sole instruction file; `CLAUDE.md` stays a relative symlink to `AGENTS.md`.
- `scripts/pantry.py` and `scripts/check_*.py` run on stdlib Python 3.11+ without virtualenvs or third-party packages.
- Every `check_*.py` run unlinks `build/reports/<mode>/receipt.json` before executing and writes a structured receipt on both pass and failure, including an explicit `scope` field stating what the check does not prove.
- Every recipe references only canonical ingredient IDs defined in `data/pantry.json`, and `check_pantry.py` fails if an excluded ingredient appears in a recipe's required ingredients.
- Every recipe follows Pantry Flow Notation (`## Cook` single uninterrupted measurement-free prose block before `## Reference quantities` at the bottom), enforced by `scripts/check_pantry.py`.
- No `.github/workflows/` files are added; verification runs locally.

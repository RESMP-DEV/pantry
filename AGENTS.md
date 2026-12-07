# pantry agent instructions

## Purpose and scope

`pantry` is a personal pantry inventory and recipe-development repository structured on the Lapis repository pattern. Its canonical GitHub home is `RESMP-DEV/pantry` (public, MIT licensed, GitHub Actions disabled).

`AGENTS.md` is the sole canonical instruction file. `CLAUDE.md` must remain a relative symlink to `AGENTS.md`; `scripts/check_quality.py` enforces this mechanically. Do not add parallel instruction, roadmap, component-summary, or speculative root directories (`reports/`, `tasks/`, `archives/`, `logs/`, `agent_workspace/`).

## Freestyle posture

`pantry` is a personal, taste-driven recipe repo, not a product codebase. It keeps the checks that carry real information and relaxes the ceremony that costs more than it returns here. Where this section conflicts with a general agent-workflow rule for work inside this repo, this section wins.

Kept, because each is cheap and load-bearing:

- Single instruction authority, with `CLAUDE.md` as a relative symlink.
- Stdlib-only runtime and the thin `justfile` dispatcher.
- Ingredient IDs resolving to `data/pantry.json`, and exclusion parity.
- Pantry Flow Notation shape: measurement-free `## Cook` prose before `## Reference quantities`.
- No `.github/workflows/`; verification runs locally.
- Machine-readable receipts for schema, format, CLI, and tooling changes.

Relaxed here, with the reason:

- A worktree only when two agents actually work this repo concurrently; a single-owner edit stays on `main`, because one checkout and no parallel stream means the worktree rule bought nothing.
- Recipe-content-only changes (prose, quantities, a variant, a tasting note) need a passing `just pantry-check`, not a fresh receipt per run. Receipts stay required for schema, format, CLI, and tooling changes.
- No split-before-read and no mid-session ledger gating inside this repo; `.agent-exemptions.json` opts this repo out of those two gates, and the opt-out is logged rather than silent.
- Recipe rows in `docs/status.md` carry no machine-receipt link; a recipe's evidence is a dated tasting log.
- One non-authority notebook, `docs/kitchen-notes.md`, is sanctioned for cross-recipe kitchen knowledge such as heat retention, hold times, and substitution lessons. It is not a second plan or status file, and nothing routes to it as authority.
- Culinary prose is never machine-gated. The checkers police structure and IDs only; no automated tier evaluates technique, balance, or taste, and none should try.
- Decision records are proportional: the full format for schema, format, and CLI changes, one dated line for a recipe-content change.

## Ingredient handling

- Do not document a standard ingredient before using it. Baseline notes on salt, oil, eggs, pasta, and the like are not a prerequisite for work; `data/pantry.json` records what is on hand, not a literature review.
- When suggesting combinations, assume there is plausibly some of an ingredient on hand. Suggesting a use for a pantry item is not a claim that it is in stock, and a suggestion must not be refused on a stock-status technicality. Only an `exclusions` entry is a hard rule, because that is a dish decision rather than a shelf fact.
- Never spend a scarce or handmade ingredient as a minor filler. Use it where it is the point of the dish. The cremini recipe is the worked example: pesto was an optional accent, it wasted the jar, and it is now an exclusion rather than an ingredient.
- When perishable fresh vegetables are logged as `confirmed_on_hand` in `data/pantry.json`, proactively nudge to use them early in upcoming cooks before they sit past peak. Do not wait for or assume a meat centerpiece is needed to start building flavor — high-heat vegetable browning (like roasted broccoli with Parmigiano or dry-seared cremini) already carries savory depth on its own.

## Receipt intake (pull-based)

When the user pastes a Costco Same-Day (or other grocery) delivery receipt:

1. Map purchased food items into `data/pantry.json` using existing stable `id` values where they match (or new snake_case `id` values), setting `status = "confirmed_on_hand"` plus optional freshness fields: `purchased_at` (`YYYY-MM-DD`), `perishability` (`quick`, `moderate`, `freezer`, or `shelf_stable`), and `quantity_note` (pack size/weight/freezer split). Note: plain-text copy-paste from Costco Same-Day / Instacart `Found (N)` order pages omits product titles; never guess which price line matches which item — ask for item names, a screenshot, or the email receipt when titles are missing.
2. Respect permanent exclusions (`carrots`, `tomatoes`, `dry_white_wine`, `heavy_cream`) unless the user explicitly bought one, and warn immediately on multi-pound fresh-vegetable buys that risk crisper decay.
3. Run `just pantry-check` and `just use-soon` so the pull-based view immediately shows what needs cooking first and which recipes match.

## Hook exemptions

`.agent-exemptions.json` at the repo root opts this repo out of specific machine gates, by name and with a reason. Only the gates named there are affected, every exempted block is appended to `~/.local/share/agent-receipts/repo-exemptions.jsonl`, and the two zero-bypass gates (skills and AppleScript automation) are never exemptable. Add an exemption only when a gate actually blocks work here, and name the blocked work in the reason.

## Honesty and scope-gating

- An investigation or recipe-brainstorming task is not authorization to build unrequested tools or web apps.
- A quality or maintenance task does not authorize feature wiring or pantry-schema redesigns.
- Keep mocks, placeholder ingredients, and un-cooked recipes labeled until replaced or exercised.
- Status distinguishes `implemented`, `exercised`, `measured`, and `proposed` for software components, and `proposed`, `cooked`, and `tuned` for recipes. A recipe authored in Markdown is `proposed`, never `cooked`, until an actual kitchen run and tasting log are recorded.
- Decision records for schema, format, and CLI changes carry the claim, pinned revision hash and dirty flag, exact command and result, receipt path, and explicit non-claims naming what the run does not prove. A recipe-content change records one dated line in the plan's work log instead.

## Establish context

1. Read [README.md](README.md) and inspect `git status --short` before editing.
2. Read [docs/architecture.md](docs/architecture.md) before changing schemas, contracts, or dispatcher interfaces.
3. Check [docs/status.md](docs/status.md) for current component and recipe status; update it only from verified code, tests, or kitchen tasting logs.
4. Follow [CONTRIBUTING.md](CONTRIBUTING.md) for checks, receipts, and work records.

## Work areas, scope, and handoff

| Work area | Owned paths | Verification owner | Handoff requirement |
| --- | --- | --- | --- |
| Pantry inventory | `data/pantry.json` | `scripts/check_pantry.py` | Valid JSON, explicit stock status, `just pantry-check` pass |
| Recipes | `recipes/*.md` | `scripts/check_pantry.py` | Valid `+++` TOML frontmatter, all ingredient IDs resolved in `data/pantry.json`, exclusion parity, `just pantry-check` pass |
| Verification and CLI | `justfile`, `scripts/*.py`, `scripts/tests/test_*.py` | `scripts/check_quality.py`, `pytest` | `just quality`, `just test-fast`, and `just test-complete` pass with fresh receipts under `build/reports/` |
| Architecture and status | `AGENTS.md`, `README.md`, `CONTRIBUTING.md`, `docs/architecture.md`, `docs/status.md` | `scripts/check_quality.py` | Single authority preserved; no duplicate status or plan files |

## Coordination rules

- Create a worktree only when two agents work this repo concurrently; otherwise stay on `main`. Worktrees, when needed, live under the primary checkout's ignored `.worktrees/` directory.
- A worker's green local test run is never integration acceptance; verify the combined tree with `just quality`, `just pantry-check`, and `just test-complete`.
- Machine-generated receipts live in ignored `build/reports/<mode>/receipt.json` and are unlinked at startup so an interrupted run cannot leave a stale PASS. Durable sanitized receipts live in tracked `evidence/`. Receipts are required for schema, format, CLI, and tooling changes; a recipe-content-only change needs a passing `just pantry-check` and no fresh receipt.

## Contracts to preserve

1. `CLAUDE.md` is a relative symlink pointing to `AGENTS.md`.
2. Zero external runtime dependencies for `scripts/pantry.py`, `scripts/check_quality.py`, and `scripts/check_pantry.py` (Python 3.11+ stdlib only; `ruff` and `pytest` are the development tools).
3. Every recipe file is a single canonical Markdown file under `recipes/` with `+++` TOML frontmatter and Pantry Flow Notation: continuous, measurement-free prose inside `## Cook` at the top (split into 2 to 3 clean stage paragraphs for prep/par-cook, sauce/sear base, and one-pot finish, with no bulleted shortcuts or inline amounts) and `## Reference quantities` placed at the bottom for recreation. No duplicate JSON twin per recipe.
4. Every ingredient referenced by a recipe resolves to a canonical item ID in `data/pantry.json`, and no recipe silently includes an item listed in its own `exclusions`.
5. No `.github/workflows/` files; all verification runs locally.

# pantry agent instructions

## Purpose and scope

`pantry` is a personal pantry inventory and recipe-development repository structured on the Lapis repository pattern. Its canonical GitHub home is `RESMP-DEV/pantry` (private, GitHub Actions disabled).

`AGENTS.md` is the sole canonical instruction file. `CLAUDE.md` must remain a relative symlink to `AGENTS.md`; `scripts/check_quality.py` enforces this mechanically. Do not add parallel instruction, roadmap, component-summary, or speculative root directories (`reports/`, `tasks/`, `archives/`, `logs/`, `agent_workspace/`).

## Honesty and scope-gating

- An investigation or recipe-brainstorming task is not authorization to build unrequested tools or web apps.
- A quality or maintenance task does not authorize feature wiring or pantry-schema redesigns.
- Keep mocks, placeholder ingredients, and un-cooked recipes labeled until replaced or exercised.
- Status distinguishes `implemented`, `exercised`, `measured`, and `proposed` for software components, and `proposed`, `cooked`, and `tuned` for recipes. A recipe authored in Markdown is `proposed`, never `cooked`, until an actual kitchen run and tasting log are recorded.
- Decision records and receipts must carry the claim, pinned revision hash and dirty flag, exact command and result, receipt path, and explicit non-claims naming what the run does not prove.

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

- One worktree per implementation agent under the primary checkout's ignored `.worktrees/` directory, created only after the shared scaffold is committed.
- A worker's green local test run is never integration acceptance; verify the combined tree with `just quality`, `just pantry-check`, and `just test-complete`.
- Machine-generated receipts live in ignored `build/reports/<mode>/receipt.json` and are unlinked at startup so an interrupted run cannot leave a stale PASS. Durable sanitized receipts live in tracked `evidence/`.

## Contracts to preserve

1. `CLAUDE.md` is a relative symlink pointing to `AGENTS.md`.
2. Zero external runtime dependencies for `scripts/pantry.py`, `scripts/check_quality.py`, and `scripts/check_pantry.py` (Python 3.11+ stdlib only; `ruff` and `pytest` are the development tools).
3. Every recipe file is a single canonical Markdown file under `recipes/` with `+++` TOML frontmatter and Pantry Flow Notation: continuous, measurement-free prose inside `## Cook` at the top (split into 2 to 3 clean stage paragraphs for prep/par-cook, sauce/sear base, and one-pot finish, with no bulleted shortcuts or inline amounts) and `## Reference quantities` placed at the bottom for recreation. No duplicate JSON twin per recipe.
4. Every ingredient referenced by a recipe resolves to a canonical item ID in `data/pantry.json`, and no recipe silently includes an item listed in its own `exclusions`.
5. No `.github/workflows/` files; all verification runs locally.

# Contributing to pantry

This document owns repository procedure: code standards, work-record format, and the required-check matrix.

## Ways to contribute

- **Fix a check or a CLI rough edge.** Run the relevant tier and include the command and exit code in your report.
- **Add a recipe.** One file under `recipes/` with valid frontmatter, and a tasting log only if you actually cooked it.
- **Make it easier to start.** `just init` and `just new-recipe <slug>` write the two files a new fork needs, with valid frontmatter and overwrite guards. Start there rather than hand-writing JSON or memorizing the schema, and extend the starter assets in `data/` rather than adding a second template.
- **Improve the documentation.** Keep `docs/architecture.md` as the single plan and `docs/status.md` as the single status owner, and do not add a parallel roadmap or component summary.

`data/pantry.json` is the maintainer's real inventory. Do not rewrite it wholesale in a pull request; change only what your contribution needs, and keep `id` values stable and snake_case because recipes refer to them.

There are no GitHub Actions workflows here. All verification is local, so run it yourself and state the commands and results in your report rather than pointing at a check you did not run.

## Code standards

- Python scripts target Python 3.11+ using only the standard library (`tomllib`, `json`, `pathlib`, `subprocess`, `argparse`, `unittest`).
- Keep `justfile` thin: every `just` target dispatches into `scripts/pantry.py`.
- Each verification domain lives in one importable `scripts/check_<domain>.py` module with colocated tests in `scripts/tests/test_<domain>.py`.
- Format and lint Python with `ruff` using `ruff.toml`. Do not bypass lint errors with blanket ignores.
- Recipe files live under `recipes/<slug>.md` with a `+++` TOML frontmatter block at the top followed by Pantry Flow Notation: continuous, measurement-free `## Cook` prose broken into 2 to 3 clear stage paragraphs (no sub-headings, no fragmented bullet shortcuts, no inline ingredient amounts), optional `## Variations`, `## Reference quantities` at the bottom for anyone recreating the dish, and a dated `## Tasting log`.
- Do not add `.github/workflows/`; all verification is local.

## Recipe honesty

- A recipe is `proposed` until it has been cooked. Do not promote one to `cooked` because it reads well.
- `tuned` means a revision was cooked again and confirmed, not that the seasoning was adjusted on paper.
- If a revision changes the ingredient set or the technique materially, move the recipe back to `proposed` and say so in its tasting log. The earlier cook stays in the log as history; the status describes the current file.

## Work-record format

For substantial work or multi-step recipe/schema changes, keep one running work record in the task context or ignored `build/<task>/work.md`:

- Objective and exclusions
- Baseline revision (`git rev-parse HEAD`) and dirty state
- Commands run, exit codes, and receipt paths
- Explicit non-claims (for example, static schema validation does not prove a recipe tastes balanced or holds an emulsion on the stove)
- Remaining work or next decision gate

## Required-check matrix

| Change scope | Required checks | Result-reuse rule |
| --- | --- | --- |
| `data/pantry.json` or `recipes/*.md` | `just pantry-check`, `just test-fast` | Reuse only if neither `data/` nor `recipes/` changed since the receipt's `source_revision` and `dirty == false` |
| `scripts/*.py`, `justfile`, `ruff.toml`, `pyproject.toml` | `just quality`, `just pantry-check`, `just test-fast`, `just test-complete` | Never reuse across Python edits; re-run full suite before commit |
| Documentation only (`README.md`, `AGENTS.md`, `CONTRIBUTING.md`, `docs/*.md`) | `just quality` | Valid if `CLAUDE.md` symlink and canonical-file checks ran against the current tree |

Recipe-content-only changes (prose, quantities, a variant, a tasting note) need a passing `just pantry-check` and no fresh receipt. Schema, format, CLI, and tooling changes do need a durable receipt under `evidence/`.

Every `check_*.py` run unlinks its target `build/reports/<mode>/receipt.json` before starting, writes a failure receipt if startup or validation aborts, and includes `recorded_at`, `platform`, `source_revision`, `dirty`, `scope`, `checks`, and `passed`.

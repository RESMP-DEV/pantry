# pantry

A single-file pantry inventory and a constraint-checked recipe library, in plain text, with a small kitchen CLI.

`pantry` keeps what your kitchen actually stocks in one JSON file and checks every recipe against it: ingredient IDs must resolve, an ingredient you have excluded from a dish can never sneak back in, and every recipe carries its own scaling and tasting history. There is no database, no server, no web app, and no runtime dependency beyond the Python standard library.

## Who it is for

People who cook from what is on hand and want the record to stay honest: what is stocked, what is deliberately excluded, and which recipes have actually been cooked rather than merely written down.

## What it does

- Tracks pantry stock in four explicit states: `confirmed_on_hand`, `reserve`, `assumed_staple`, and `explicitly_absent`.
- Validates every recipe's TOML frontmatter against that inventory, and rejects a recipe that requires an ingredient it has excluded or one marked `explicitly_absent`.
- Scales any recipe by servings or by anchor-ingredient amount from the command line.
- Enforces Pantry Flow Notation: a measurement-free `## Cook` narrative at the top, and `## Reference quantities` at the bottom for recreation.
- Separates `proposed`, `cooked`, and `tuned`, so a written recipe is never mistaken for a tested one.

## Requirements

- Python 3.11 or newer, standard library only, for the CLI and the checkers.
- [`just`](https://github.com/casey/just) is optional. Every target is a one-line wrapper around `python3 scripts/pantry.py <verb>`, so the dispatcher works without it.
- `ruff` and `pytest` only if you want to run this repository's own checks.

No virtualenv is required for the kitchen verbs.

## Quick start

```bash
just                       # list dispatcher commands
just init                  # start your own kitchen: writes a generic starter pantry
just inventory             # what is on hand, grouped by stock status
just recipes               # every recipe, its status, and whether it validates
just new-recipe my-dish "My Dish"  # write a valid starter recipe you can fill in
just show cremini-yolk-glaze-pasta
just show cremini-yolk-glaze-pasta --servings 4
just show cremini-yolk-glaze-pasta --anchor 12 --variant spaghetti-carbonara-style
```

Without `just`:

```bash
python3 scripts/pantry.py inventory
python3 scripts/pantry.py show cremini-yolk-glaze-pasta --servings 4
```

## How the data fits together

`data/pantry.json` is the single source of ingredient identity. Every item has a stable snake_case `id`, a display `name`, a `category`, a `default_unit`, and a `status`:

| Status | Meaning |
| --- | --- |
| `confirmed_on_hand` | You have checked, and it is there. |
| `reserve` | Held back for a specific use, not for everyday cooking. |
| `assumed_staple` | Plausibly on hand, not yet confirmed; usable in a recipe. |
| `explicitly_absent` | Not stocked, or deliberately kept out. A recipe may not require it. |

`recipes/<slug>.md` holds one recipe per file. The `+++` TOML frontmatter is machine-checked; the Markdown body is for the cook. A recipe may list an ingredient in `exclusions`, and the checker then rejects that ingredient anywhere in the recipe, required or optional. That is how a dish decision such as "no pesto in this one" becomes permanent instead of a note someone forgets.

Statuses mean what they say: a recipe is `proposed` until a real kitchen run and a tasting log exist, `cooked` once it has been made, and `tuned` only after a revision has been cooked again and confirmed.

## Make it yours

`data/pantry.json` in this repository is the maintainer's real inventory, not a sample. That is deliberate: the recipes are real cooking, and the inventory is part of the record. It is also exactly why a fork needs a starting point of its own, because otherwise you inherit someone else's shelves and every recipe validates against food you do not have.

```bash
just init          # writes a generic 10-item starter pantry, refuses to overwrite
just init --force  # replace the maintainer's inventory with the starter
```

`init` copies `data/pantry.starter.json` over `data/pantry.json` and refuses to overwrite without `--force`, so you cannot destroy your own inventory by accident. Then edit the result: set each `status` to what your shelves actually hold, delete what you will never stock, and add what you buy. Keep each `id` stable and snake_case, because recipes refer to it.

One consequence to expect: the recipes under `recipes/` are real cooking written against the pantry they shipped with, so after `init --force` they will not validate against a generic starter pantry. That is not a bug, and `init` says so when it replaces an existing inventory. Delete or adapt the recipes you do not want, then run `just pantry-check` again.

## Add a recipe

```bash
just new-recipe tuesday-eggs "Tuesday Eggs"
```

That writes `recipes/tuesday-eggs.md` with valid frontmatter, two Cook paragraphs, reference quantities, and an empty tasting log, all of which pass `just pantry-check` against the starter pantry. Rewrite the narrative and the amounts, then run the check again. The slug must be lowercase kebab-case and must match the filename.

`just` binds the title as one parameter, so a multi-word title survives; if you call the dispatcher directly instead, quote it: `python3 scripts/pantry.py new-recipe tuesday-eggs --title "Tuesday Eggs"`.

If you would rather write the file by hand, this is the shape:

```markdown
+++
slug = "tuesday-eggs"
title = "Tuesday Eggs"
status = "proposed"
servings = 2
anchor_ingredient = "eggs"
sauce_weight = "light"
exclusions = []

[[ingredients]]
id = "eggs"
amount = 3
unit = "piece"
role = "base"

[[ingredients]]
id = "kosher_salt"
amount = 0.25
unit = "tsp"
role = "seasoning"
+++

## Cook

Melt a little fat in a pan over medium heat while you crack the eggs into a bowl and season them.

Cook the eggs gently, pulling the pan off the heat before they set fully, and plate them.

## Reference quantities

- Eggs: 3
- Kosher salt: 1/4 tsp
```

The `## Cook` section carries no ingredient amounts. Put every measurement in `## Reference quantities`; the checker rejects inline ingredient quantities in the cook narrative, which keeps the stove-readable prose free of numbers while still letting someone recreate the dish later.

## Verify

```bash
just quality        # layout, CLAUDE.md symlink, .gitignore invariants, Ruff, fast tests
just pantry-check   # pantry schema, recipe frontmatter, ingredient resolution, exclusions
just test-fast      # fast offline unit tier (<5s)
just test-complete  # subprocess and end-to-end tier
```

Each run writes a machine-readable receipt to `build/reports/<mode>/receipt.json` and unlinks any stale receipt first, so an interrupted run cannot leave a stale PASS on disk. Verification runs locally; there are no GitHub Actions workflows in this repository.

## Releases

There is no tagged release yet. `CHANGELOG.md` tracks `Unreleased`, and the first tagged release will be `v0.1.0`.

This repository has no GitHub Actions by policy, so a release is a local procedure:

1. Run `just quality`, `just pantry-check`, `just test-fast`, and `just test-complete`, and confirm all four exit 0.
2. Confirm `CHANGELOG.md` describes the release and that `docs/status.md` still matches what the tests actually prove.
3. Tag `vX.Y.Z` on the verified commit and push the tag.

The repository is private. Publishing it is a separate decision, not a step in this checklist, and the release documentation here is written so that decision needs no further change to the repository content.

Two GitHub-side items sit outside the repository content: repository topics are set, and private vulnerability reporting is not enabled, because the active `gh` token lacks the `security_events` scope that endpoint requires. `SECURITY.md` documents the second honestly rather than pointing at a channel that does not exist.

## Repository layout

| Path | Owns |
| --- | --- |
| `data/pantry.json` | Ingredient identity and stock status. |
| `recipes/*.md` | One file per recipe: frontmatter, cook narrative, reference quantities, tasting log. |
| `scripts/pantry.py` | The dispatcher and kitchen renderer. |
| `scripts/check_pantry.py` | Pantry and recipe contract checks. |
| `scripts/check_quality.py` | Repository hygiene checks. |
| `scripts/tests/` | Fast and complete test tiers. |
| `docs/architecture.md` | The single plan: priorities, ownership, open choices, work log. |
| `docs/status.md` | The single status owner: what is implemented, exercised, cooked, or tuned. |
| `evidence/` | Durable, sanitized verification receipts. |

## Status and evidence

[docs/status.md](docs/status.md) is the only place that claims a component is implemented or a recipe is cooked, and every claim there links its evidence. If a status and a receipt disagree, the receipt wins.

## For agents

`AGENTS.md` is the canonical instruction file for coding agents working in this repository, and `CLAUDE.md` is a relative symlink to it. `.agent-exemptions.json` records which machine-local workflow gates this repository deliberately opts out of. Neither is needed to cook from the recipes or to run the checks; they exist for the maintainer's agent tooling.

## License

[MIT](LICENSE).

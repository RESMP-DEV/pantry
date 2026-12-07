# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed

- The repository is public, MIT licensed, with a published `v0.1.0` release.
- `SECURITY.md` is right-sized to the actual surface: no network, no auth, no
  dependencies, so the realistic defects are correctness and honesty bugs rather
  than vulnerabilities. Private vulnerability reporting is enabled.

## [0.1.0] - 2026-12-06

### Added

- MIT `LICENSE`.
- `README.md` written as an external entry point: requirements, the four pantry
  stock states, how an exclusion becomes permanent, a minimal copyable recipe,
  and the local verification commands.
- `CONTRIBUTING.md` with contribution paths, code standards, a recipe-honesty
  section, and the required-check matrix.
- `SECURITY.md` and `CODE_OF_CONDUCT.md`.
- Issue and pull request templates under `.github/`.
- `init` and `new-recipe` verbs with `just` targets, so a fork can write a starter
  pantry and a valid recipe scaffold instead of hand-writing JSON or memorizing
  the frontmatter schema. `init` refuses to overwrite without `--force`.
- `data/pantry.starter.json` and `data/recipe_template.md`, the two starter assets
  those verbs copy from.
- `cured_pork`, `dry_white_wine`, `lemon`, `walnuts`, and `spaghetti_pasta`
  pantry items.
- A `spaghetti-carbonara-style` recipe variant.
- A fast regression test that pins the meat and brightener as required recipe
  ingredients, so a later edit cannot quietly demote them to optional garnishes.
- `__version__` and a `--version` flag, so a release tag and the code cannot
  drift apart silently.
- `LICENSE` is now required by `scripts/check_quality.py`, so a fork cannot
  silently lose its license.

### Changed

- `data/pantry.json`: the generic `acid_brightener` item is split into concrete
  `dry_white_wine` and `lemon` items, and the `bacon` item is replaced by a
  flexible `cured_pork` family that treats Chinese sausage (lap cheong) as a
  first-class option and does not assume bacon.
- `recipes/cremini-yolk-glaze-pasta.md` is rebuilt as a carbonara-style dish
  with a required cured-pork family, a required dry white wine deglaze and
  fresh lemon finish, and toasted walnuts as the kernel half of the nutty
  aspect. Status returns to `proposed` because the revision is un-cooked.
- The dried-morel variant is renamed from "No-Bacon Umami Upgrade" to
  "Dried-Morel Depth Boost" and states that it does not stand in for the cured
  pork.
- `CODE_OF_CONDUCT.md` is condensed to a short statement adapted from the
  Contributor Covenant, because 134 lines of boilerplate carried no information
  for a project this size.

### Fixed

- `scripts/check_pantry.py` scopes the inline-measurement rule to
  ingredient-governed quantities, enforces the two-to-three Cook paragraph
  rule, and applies exclusion parity to optional ingredients.
- `scripts/check_quality.py` and `scripts/pantry.py` write honest receipts,
  real exit codes, and one-line user errors instead of tracebacks.
- The complete-tier subprocess test no longer overwrites the repository's own
  receipts.
- `scripts/pantry.py` prints the destination pantry item's own notes when a
  variant swaps an ingredient, instead of leaving the base ingredient's note
  under the new name.
- `scripts/check_pantry.py` no longer treats "2 cups pasta water" as a pasta
  quantity; the matched ingredient now has to close the noun phrase.

[Unreleased]: https://github.com/RESMP-DEV/pantry/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/RESMP-DEV/pantry/releases/tag/v0.1.0

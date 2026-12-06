# pantry

Personal pantry inventory, constraint-checked recipe library, and kitchen scaling CLI.

`pantry` tracks what ingredients are typically stocked, explicitly absent, or held in reserve, and pairs that inventory with single-file Markdown recipes whose structured TOML frontmatter is checked mechanically against pantry stock, exclusions, and scaling ratios.

## Where things live

- [docs/status.md](docs/status.md): sole status owner for implemented components, recipe test status, and linked evidence receipts.
- [docs/architecture.md](docs/architecture.md): single plan, priority ordering, ownership boundaries, open choices, chronological work log, and contracts to preserve.
- [CONTRIBUTING.md](CONTRIBUTING.md): code standards, work-record format, and required-check matrix.
- [AGENTS.md](AGENTS.md): canonical agent instructions (`CLAUDE.md` is a relative symlink to it).
- [data/pantry.json](data/pantry.json): structured pantry inventory with explicit stock states (`confirmed_on_hand`, `reserve`, `assumed_staple`, `explicitly_absent`).
- [recipes/](recipes/): one Markdown file per recipe with TOML frontmatter (`+++ ... +++`) verified by `scripts/check_pantry.py`.
- [evidence/](evidence/): durable sanitized verification receipts.

## Quick start

```bash
just                  # list dispatcher commands
just quality          # repo invariants, ruff lint/format, and fast unit checks
just pantry-check     # validate pantry inventory, recipe schemas, and stock coverage
just test-fast        # fast offline pytest tier (<5s)
just test-complete    # subprocess and end-to-end CLI verification tier
just inventory        # print current pantry stock grouped by status
just recipes          # list recipes and pantry fit
just show cremini-yolk-glaze-pasta --servings 2
```

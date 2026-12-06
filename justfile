default:
    @python3 scripts/pantry.py

# Run repository structure, Ruff lint/format, and fast unit checks; writes receipt.
quality:
    python3 scripts/pantry.py quality

# Validate pantry inventory, recipe frontmatter, cross-references, and constraints.
pantry-check:
    python3 scripts/pantry.py check

# Fast offline unit tests (<5s).
test-fast:
    python3 scripts/pantry.py test-fast

# Complete subprocess and end-to-end CLI verification tier.
test-complete:
    python3 scripts/pantry.py test-complete

# Format Python scripts with Ruff.
format:
    python3 scripts/pantry.py format

# List tracked pantry items grouped by stock status.
inventory *args:
    python3 scripts/pantry.py inventory {{args}}

# List recipes and show which match current pantry stock and exclusions.
recipes *args:
    python3 scripts/pantry.py recipes {{args}}

# Render a recipe for kitchen use, optionally scaled by servings or anchor amount.
show slug *args:
    python3 scripts/pantry.py show {{slug}} {{args}}

# Security policy

## Scope

`pantry` is a local, offline, standard-library-only repository. The CLI and the checkers read and write files inside the checkout, call `git` for revision metadata, and invoke `ruff` and `pytest` when you ask for those checks. They make no network requests, send no telemetry, and have no third-party runtime dependencies. There is no server, no web surface, and no credential handling.

That means this project has almost no security surface. Nothing here accepts input from an untrusted party, crosses a privilege boundary, or holds data it did not already have.

## What is actually worth reporting

The realistic defects are correctness and honesty bugs rather than vulnerabilities:

- a checker that passes a recipe it should reject, for example a required ingredient the pantry marks `explicitly_absent`, or an ingredient also listed in the recipe's own `exclusions`;
- a receipt that claims a check ran when it did not, which is why every `check_*.py` unlinks its receipt before starting and writes a failure receipt when a run aborts;
- a fork that silently loses its `LICENSE`, which is why `scripts/check_quality.py` requires the file.

Open a normal issue for any of those. If you believe you have found a genuine security issue, report it privately at https://github.com/RESMP-DEV/pantry/security/advisories/new, which is enabled on this repository.

## Supported versions

`v0.1.0` is the current release. Only `main` is supported.

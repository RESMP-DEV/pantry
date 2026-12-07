# Security policy

## Supported versions

This project has no tagged release yet. Only the current `main` branch is
supported.

## Scope

`pantry` is a local, offline, standard-library-only repository. The CLI and the
checkers read and write files inside the checkout, call `git` for revision
metadata, and invoke `ruff` and `pytest` when you ask for those checks. They
make no network requests, send no telemetry, and have no third-party runtime
dependencies. There is no server, no web surface, and no credential handling.

That leaves a narrow, entirely local threat model:

- a checker that passes a recipe it should reject, for example a required
  ingredient the pantry marks `explicitly_absent`, or an ingredient that is
  also listed in the recipe's own `exclusions`;
- a receipt that claims a check ran when it did not, which is why every
  `check_*.py` unlinks its receipt before starting and writes a failure receipt
  when a run aborts;
- a fork that silently loses its `LICENSE`, which is why
  `scripts/check_quality.py` requires the file.

## Reporting a vulnerability

Open an issue in this repository and mark it clearly as a security report, or
contact the maintainer directly if you have another channel. Include the commit
hash and the command that reproduces the behavior.

Private vulnerability reporting is **not** currently enabled on this repository,
so there is no guaranteed-private intake yet. Enabling it is on the release
checklist in the README. Until then, if a report is sensitive, say so in the
issue and a maintainer will move it out of public view.

## Non-goals

This repository is not a service. It has no authentication, no network
listener, and no data beyond the files in the checkout, so there is nothing to
deny, escalate, or exfiltrate.

---
name: Bug report
about: Report a checker, CLI, or recipe-contract problem
title: ""
labels: ""
assignees: ""
---

## What happened

A clear description of the bug.

## Command and exit code

```console
$ just pantry-check
```

Paste the actual output, including the exit code. A checker that reports PASS
when it should fail, or a receipt that claims a check that did not run, is a bug
even if nothing crashes.

## What you expected

## Revision

`git rev-parse HEAD`, and whether the tree was dirty when you ran it.

## Which layer

- [ ] A checker that passes something it should reject
- [ ] A receipt that claims a check that did not run
- [ ] The CLI rendering or scaling
- [ ] A recipe contract (frontmatter, ingredient IDs, exclusions)
- [ ] Documentation

## What you confirmed versus inferred

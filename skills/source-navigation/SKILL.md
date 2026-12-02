---
name: source-navigation
description: Use when tracing where a symbol is defined, used or tested in a committed Git checkout. On first use, inspect the repository and adapt the search profile before querying. For a known line, open the source directly.
---

# Source navigation

## First use in a checkout

Run this from the skill folder, substituting the local checkout and the revision being investigated.

```sh
python scripts/adapt.py /path/to/checkout --rev HEAD
```

If the status is `ready`, use the saved profile. If it is `adaptation_required`, complete these steps before the first search.

1. Inspect the returned directory inventory and read the committed README or build manifest. Identify where implementation, documentation and tests live. Use the project layout to choose a profile. Keep the scope broad when future questions may span several directories.
2. Choose `portable` for documentation, policy or mixed text. Choose `code-context` when source declarations, nearby lines, callers and tests are central. An empty include list covers all eligible files. Keep Graphify optional for individual relationship questions.
3. If the user has supplied a profile template, check its paths against the inventory. Apply that template or create a small JSON profile outside the target checkout. When the general text strategy and whole-tree scope already fit the project, register that explicit choice with `--use-defaults`. Make this routine choice yourself within the user's scope.

```sh
python scripts/adapt.py /path/to/checkout --apply /path/to/profile.json
```

The saved choice applies to subsequent searches in that checkout. To revise a choice, review the layout again and use `--apply /path/to/profile.json --replace`. If a search reports first use, complete the same setup and retry the original question.

## Search and verify

Use a concrete identifier as the seed. Supply the question and read the returned source at the reported commit.

```sh
python scripts/ask.py /path/to/checkout --rev HEAD --seed renderPreview "Where is renderPreview called before saving?"
```

Use `scripts/batch.py` for a JSON array of seed/question objects. Both entry points use the same profile. Additional `--include` and `--exclude` flags narrow a lookup. Use `--related` with the separate Graphify environment for structural evidence when needed. For uncommitted edits, inspect the working tree directly.

When answering, follow connections into the surrounding source and tests. Cite the decisive file and line for each claim. The [runtime guide](scripts/README.md) covers the profile format, setup, cache and removal.

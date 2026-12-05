---
name: just-retro
description: Session retrospective with engineering checklist, cited primary sources, and deterministic fixes (linters, tests, pre-commit) before rules.
disable-model-invocation: true
---

# just-retro

Inspect the current session or a user-provided log path (ask if none is given, since transcript paths vary across clients) and list repeated mistakes, wasted retries, or sloppy code patterns.

## Engineering checklist (verify with tools, cite primary sources)

For every issue found, check these questions and include a **Sources** table (`Finding | Primary Source (URL or file:symbol) | Verified`) — never rely on memory alone:
1. **Language & runner standards:** Does file/symbol naming and test structure match official ecosystem conventions (e.g., PEP 8 `snake_case`, `unittest`/`pytest` `test_*.py` discovery)?
2. **Resource & memory safety:** Are files, sockets, and processes opened with context managers (`with`) and bounded sizes/timeouts?
3. **Complexity & dispatch:** Are long `if`/`elif` chains replaced by lookup tables, mappings, or small helpers (check linter complexity rules like `C901`, `PLR0912`)?
4. **Linter & static checks:** Run the stack's strict linter/typechecker (`ruff`, `eslint`, `tsc`, `clippy`) instead of trusting default settings.
5. **No AI slop:** Are identifiers in English, free of magic numbers and redundant comments, and backed by real tests?

## Fix the earliest deterministic layer first

1. Compiler, strict linter, formatter, or `pre-commit` (zero token cost).
2. Automated test (`unittest`/`pytest`) or `hooks/guardrail.py`.
3. An on-demand skill edit.
4. An always-loaded rule only as a last resort, keeping `rules/AGENTS.md` and `AGENTS.md` under budget.

Flag any existing rule that is redundant or never triggered so it can be removed.

---
name: just-code-design
description: Design lean, deep modules and refactor safely: 6-step smallest-change ladder, domain-named files (no utils/helpers), trust-boundary safety floor, and shortcut debt markers.
---

# just-code-design

Write the smallest change that holds up under real use. Read all callers before changing or extracting anything.

## Pick the simplest rung that works

Stop at the first step that solves the problem cleanly:
1. Skip it if the behavior does not need to exist.
2. Reuse an existing function or module in the repo.
3. Use the language stdlib, OS, or native HTML/CSS (for example `<input type="date">` instead of a custom calendar widget).
4. Use a dependency already in the project.
5. Keep it inline in a few clear lines instead of wrapping it.
6. Write a small deep module with a narrow public interface and shallow nesting.

## Naming and boundaries

Write all code, identifiers, filenames, and comments in English following the language's official style guide and standard folder layout (`src/`, `tests/`, `docs/`, `scripts/`):
- Name files after what they own using ecosystem idioms (`invoice_parser.py` per PEP 8, `tab-group-state.ts` or `TabGroupState.tsx` for TS/React). Never create `utils`, `helpers`, `common`, or `misc` files, and reserve `test_*` / `*.test.*` strictly for real test-runner modules.
- Run the project's linter and formatter alongside tests so style rules are enforced deterministically.
- Clean up only unused imports or variables you introduced; if you spot unrelated dead code, report it instead of deleting it.

Simplicity never cuts input validation at trust boundaries, error handling that prevents data loss, security checks, accessibility, or updating every affected caller and test.

When you intentionally defer scale work, leave a one-line comment `shortcut: <current limit>, <when to upgrade>` so `just-review` can track it. Remove redundant, outdated, or workaround-hiding comments (fix the underlying bug instead) and keep only non-obvious "why" notes.

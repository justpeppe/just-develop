# just-develop

Public, client-agnostic setup for Antigravity and Claude Code/Desktop. Store machine-specific paths, credentials, and stack conventions in local client or target-repository configs.

## High-risk areas

- `hooks/guardrail.py`: best-effort filter (not a security boundary) for destructive git commands, hook-skipping config and env overrides, project secret reads, and large transcript reads.
- `hooks/git/` (`pre-commit`, `commit-msg`): enforce commit format and pre-commit tests.

## Branching, hygiene, and commits

- Name the active branch `<type>/<slug>` (two levels, lowercase; `<type>` is `feat`, `fix`, `refactor`, `docs`, `test`, or `chore`).
- Commits add a required scope after the type: `flow`, `hooks`, `scripts`, `skills`, `docs`, or `tests`.
- Keep `.just/` strictly for active multi-step specs and tickets; remove closed work before final merge to `main`.

## Verification

Run after every edit (`exit 0`):

- `python -X utf8 -I tests/run.py`

## Architectural decisions

Before changing architecture or flow rules, read `DECISIONS.md`; record accepted or rejected architectural choices there with pros, cons, source, and date.

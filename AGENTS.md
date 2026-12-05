# just-develop

Public, client-agnostic setup for Antigravity, Claude Code/Desktop, and Codex. Store machine-specific paths, credentials, and stack conventions in local client or target-repository configs.

## High-risk areas

- `hooks/guardrail.py`: best-effort filter (not a security boundary) for destructive git commands, hook-skipping config and env overrides, project secret reads, and large transcript reads.
- `hooks/git/` (`pre-commit`, `commit-msg`): enforce commit format and pre-commit tests.

## Branching, hygiene, and commits

- Name the active branch `<type>/<slug>` (two levels, lowercase; `<type>` is `feat`, `fix`, `refactor`, `docs`, `test`, or `chore`).
- Commits use `<type>(<scope>): <description>` (scopes: `flow`, `hooks`, `scripts`, `skills`, `docs`, `tests`) or `merge: <description>`.
- Keep `.just/` strictly for active plans/tasks and local archives (`.just/archive/<YYYY-MM-DD>-<slug>/`); `.just/` is gitignored.

## Verification

Run after every edit (`exit 0`):

- `python -X utf8 -I tests/run.py`

## Architectural decisions

Before changing architecture or flow rules, read `DECISIONS.md`; record accepted or rejected architectural choices there with pros, cons, source, and date.

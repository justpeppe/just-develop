---
name: just-setup
description: Optional, non-invasive local repo setup for just-develop: .git/info/exclude for .just/, pre-commit check, and optional personal config pointer.
disable-model-invocation: true
---

# just-setup

`just-develop` works as an additive plugin with zero repo files required. Run this setup only when you want local `.just/` exclusions or optional repo hygiene.

## 1. Explore read-only

- Detect stack, build manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, `.dproj`), linters/formatters (`ruff`, `eslint`, `prettier`, `tsc`, `clippy`), and CI workflows.
- Check existing test/lint commands, `.git/hooks/`, `core.hooksPath`, and `.pre-commit-config.yaml`.
- Check `.git/info/exclude`, `AGENTS.md`, `CLAUDE.md`, `CODING_STANDARDS.md`, `.just/` (or legacy `.scratch/`), and `docs/`.

## 2. Audit existing `.just/` and `docs/`

If `.just/`, `.scratch/`, or local `docs/` exist, classify each item as active work (keep in `.just/<slug>/`), durable docs (keep in `docs/`), closed/retired artifacts (archive outside the repo), or regenerable build output. Ask the user to confirm before moving or deleting anything.

## 3. Draft and apply (opt-in only)

Wait for user approval, then apply only what the user opted into:
1. Add `.just/` to `.git/info/exclude` so active plans stay local to your clone and never affect teammates.
2. Only if the user explicitly asks to document repo conventions, update the repo's existing `AGENTS.md` or `CLAUDE.md` with stack, real test and linter commands, commit scopes, and code conventions (English identifiers, standard folder layout, language-idiomatic file naming). Never overwrite existing team rules.
3. If the user opts into `pre-commit`, generate `.pre-commit-config.yaml` (running the stack's linter/formatter, blocking excluded local files, and enforcing a `bytes // 4 <= 5000` cap on staged authored files as in `scripts/check_token_cap.py`) and run `pre-commit install --overwrite` + `pre-commit run --all-files`.
4. Optionally run `git config merge.ff false` if the user wants local merges on this repo to always preserve branch history (`--no-ff`) without dummy commits.
5. Mention `examples/personal-config/` as an optional experiment if the user wants to version personal preferences (for example in a separate `just-agents-config` repo) outside shared project repos, and confirm `git status -s` is clean.

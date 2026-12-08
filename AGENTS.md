# just-develop contributor rules

`just-develop` is a public, cross-client plugin for Claude Code, Codex, Antigravity, Gemini CLI, and
`npx skills`. This file governs development of the repository itself; it is never shipped as plugin
rules.

## Never commit
- Machine paths, personal profiles, credentials, tokens, or anything under `.just/`.
- Generated caches such as `__pycache__/`, `.ruff_cache/`, or editor metadata.

## Branches and commits
- Branch names: `<type>/<slug>` where `type` is one of `feat`, `fix`, `refactor`, `docs`, `test`,
  `chore`; `slug` is lowercase words joined by `-`.
- Commit format: `<type>(<scope>): <description>` with `scope` from `flow`, `hooks`, `scripts`,
  `skills`, `docs`, `tests`, `evals`, or `merge: <description>`.
- Subject: one line, at most 15 words, compact and specific, zero `Co-Authored-By` trailers.

## Local state
- Everything under `.just/` (plans, prototypes, research, archive, rewind, and personal
  `.just/decisions/` notes) stays strictly local and is never committed. Before writing inside
  `.just/`, add `.just/` once to `git rev-parse --git-path info/exclude`.

## Verification
Run all of these after every edit; each must exit `0`:
- `python3 -X utf8 -I tests/run.py`
- `python3 -X utf8 -I scripts/sync_version.py --check`
- `ruff check . && ruff format --check .`

## Skill structure
Every `skills/<name>/SKILL.md` uses: frontmatter -> `# <name>` + 1-line purpose -> optional top-level rules/output/boundaries -> body in one of three shapes -> final `## Done when` section:
- **Sequential procedures** (`just-aim-higher`, `just-debug`, `just-develop`, `just-handoff`, `just-research`, `just-rewind`, `just-setup`): `## Step <N> — <Action>` (em-dash `—`, consecutive integers starting at `0` or `1`; no `Phase`, `Step N:`, or bare `## 1.`).
- **Multi-mode skills** (`just-ask`, `just-code-review`, `just-prototype`): `## Mode <N> — <Name>` (em-dash `—`, consecutive integers starting at `1`).
- **Principles / checklists** (`just-code-design`, `just-tdd`, `just-ux-and-ui`): short imperative thematic `## <Topic>` headings (no bare `## 1.` numbering).

## Decisions
Keep personal architectural decision notes locally under `.just/decisions/` with date, status,
pros/cons, and source; never commit `.just/`.

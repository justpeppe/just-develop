---
name: just-setup
disable-model-invocation: true
description: "Audit repo automations read-only, optionally research gaps and apply local hygiene, a file-size check, or a personal standards skill (/just-setup)."
---

# just-setup

Run ONLY when explicitly requested by the user; do not auto-invoke.

Step 1 is always read-only and is the default. Step 2 (web research) and Step 3 (local
changes) run only after the user confirms, Step 3 one action at a time. Actions 1–3 change only
this repo or clone; Action 4 writes one new file in the user's home, only after a fresh yes naming
its exact path.

## Step 1 — Cross-Client Readiness Audit (read-only)

Inspect, without modifying anything. First run `git rev-parse --is-inside-work-tree`; outside git,
audit the folder anyway, say so, and skip git-only items. Report other git errors as they are.

- Stack and manifests: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`, lockfiles.
- Test, lint, format, type-check, and build commands, plus CI workflows under `.github/workflows/`.
- Agent entrypoints and configs: `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.codex/`, `.agents/`,
  `.antigravity-plugin/`, `gemini-extension.json`, `.mcp.json`.
- In `<home-dir>`, only files the user points at, and only existence and size; read contents after
  explicit consent. Never read private env or key files.
- `.just/`, `docs/`, scripts, and Makefiles that encode project workflow.

Also check:

- Rules written only as prose with no deterministic check (for example a commit format with no
  `commit-msg` hook or CI step).
- Doc claims: confirm on disk that documented paths exist and commands are defined.
- A `CLAUDE.md` beside `AGENTS.md` that does not import `@AGENTS.md`: Claude Code may never load it.

Open with a short, plain-language summary (no terminal jargon) of what is healthy and what to fix first, plus one line `Checked: YYYY-MM-DD`. Then print a short repo profile and **at most 6 recommendations total** across these five areas (prefer checks that run locally on the user's PC rather than adding noisy remote CI workflows unless explicitly asked; skip any area with nothing concrete to improve and never pad to reach 6):

| Area | What to evaluate |
| --- | --- |
| Verification & Local Checks | Missing, flaky, or unrecorded local test, lint, format, type-check, or build commands on this PC (keep remote workflows minimal, such as releases) |
| Agent Entrypoints & Portability | Duplicate `AGENTS.md`/`CLAUDE.md` conflicts, stale pointers, client incompatibilities |
| Local-State Safety | Unexcluded `.just/`, `.gitignore` pollution, secret or machine-path scan gaps |
| Deterministic Guardrails | Missing local linter, formatter, stack-appropriate strict type-checking (gradual on legacy repos, e.g. mypy/pyright/tsc), complexity/safety lint rules, optional import-cycle checks, or recommended pre-commit checks on this PC |
| MCP Servers & Plugins | Concrete cases removing repeated lookups; on web repos only, optional `modern-web-guidance` (disclosing npm download and Google search telemetry with `DISABLE_TELEMETRY=1`) |

Each recommendation must include:

- **Observed signal:** a code pointer (file plus key, heading, or line) or exact command output.
- **Why:** the friction it removes, in one sentence.
- **Impact:** `High` or `Medium`.
- **Portable action + client mapping:** what to change, plus equivalents across Claude Code,
  Codex, Antigravity, Gemini CLI / Qwen Code, and `npx skills` when they differ.
- Mark inferred items `unverified`; the date line covers directly inspected ones.

End Step 1 with the explicit sentence: **No files were modified.** Offer Step 3 only if the user
asks to apply local hygiene. Never write a hook, linter, MCP config, or CI workflow automatically;
the only hook this skill writes is the one the user confirms in Action 3.

## Step 2 — Bounded Standards Research (gap-triggered, optional)

First, locally only: mark each target `present`, `missing`, or `conflicting`, noting actual versions:

1. Linter, formatter, type checker.
2. Test runner.
3. Framework and language idioms for the version in use.
4. Agent instructions.
5. Local enforcement hooks and verification commands on this PC (remote CI only if requested).

If nothing is `missing` or `conflicting`, skip this step. Otherwise name the gaps and ask once. On
yes, `Call the Skill tool with "just-research"` (or research inline) for those targets only, answering
in chat. Budget: at most 5 targets, 2 primary sources per target, 10 fetches total, one pass, each
claim anchored to a version and date. Leftover gaps are reported, not chased.

Turn each finding into the first of these that works: (1) config of a tool the repo already has; (2) a
local test, hook, or check command on this PC; (3) reactive policy discovery — suggest one concise
constraint line (such as a browser support floor or local verify command) for `## Agent conventions`
and write it only on explicit yes; (4) nothing. Never paste a style guide. The total stays at most 6
recommendations.

## Step 3 — Strict opt-in apply (four actions)

Ask for confirmation before each action. Declining one does not confirm or cancel another. Outside
git, Actions 1 and 3 do not apply; Actions 2 and 4 do.

### Action 1 — local `.just/` exclusion

1. Resolve the exact exclude file with `git rev-parse --git-path info/exclude`. It works in main
   repositories, linked worktrees, and submodules.
2. If `.just/` is absent, append the single line `.just/` to that file. If it is already present,
   change nothing.
3. Never edit `.gitignore`, never commit the exclude file, and never create `.just/` content as part
   of this action.
4. Verify with Python or `grep -c` against that exact file, not with `git status -s`.

### Action 2 — additive `## Agent conventions` block

1. Choose the target file:
   - If `AGENTS.md` exists, update `AGENTS.md`, even when `CLAUDE.md` imports `@AGENTS.md`.
   - Else, if `CLAUDE.md` exists alone, update `CLAUDE.md`.
   - If neither exists and the user explicitly asks to create one, ask which file name
     (`AGENTS.md` or `CLAUDE.md`) before creating it.
2. Update `## Agent conventions` in place without overwriting surrounding team rules, wrapping the
   managed region in neutral HTML comment markers:

   ```markdown
   <!-- agent-conventions:start -->
   ## Agent conventions
   ...
   <!-- agent-conventions:end -->
   ```

3. If the markers already exist, replace only the content between them. If a plain
   `## Agent conventions` heading exists without markers, wrap that section rather than duplicating
   it.
4. Keep the block short: run commands, verification expectations, local-state rules, and which MCP
   servers subagents can reach (or that only the main chat can; `unverified` if not tested). Link to
   existing docs by relative path instead of copying them.
5. After writing, run `git diff --stat` (outside git, reread the file) and confirm only the confirmed
   instruction file changed.

### Action 3 — local file-size ratchet (`20,000 B`)

Never preselected silently, never a `PreToolUse` hook. Explain in plain words: commits in this clone
are refused when a file newly exceeds 20,000 B or an already-large one grows over 1,000 B at once.
On yes, follow `references/size-ratchet.md` exactly. It never overwrites an existing hook or hook
manager and writes nothing tracked.

### Action 4 — personal `coding-standards` skill (optional)

Never preselected; offer it once at the end of Step 3. It holds the user's own cross-repo style
(the repo's `## Agent conventions` hold team rules for this repo only).

1. Ask for the exact path, offering the Claude Code default
   `~/.claude/skills/coding-standards/SKILL.md`; for other clients, use their user-level skills
   folder and mark it `unverified` unless their docs were checked this session.
2. Never overwrite an existing file: if the path exists, report it and stop.
3. Write a skeleton only: frontmatter (`name: coding-standards`, a one-line `description`), the line
   `Repo rules win: if AGENTS.md or CLAUDE.md says otherwise, follow the repo.`, and the headings
   `## Naming`, `## Errors`, `## Tests`, `## Comments`, each with one `<your rule>` placeholder.
   The placeholders hold no style content, so this is not a pasted style guide; the user fills them.
4. Reread the file and print its path.

## Done when

- Step 1 reported verified signals and at most 6 recommendations, and stated that no files changed.
- If Step 2 ran, it stayed within budget and only targeted gaps.
- If Action 1 ran, `.just/` appears once in `git rev-parse --git-path info/exclude`.
- If Action 2 ran, `git diff --stat` shows only the confirmed instruction file and the block is
  idempotent on a second run.
- If Action 3 ran, the script and one marked shim exist and a test run was reported, or the reason it
  was skipped was stated.
- If Action 4 ran, a new skeleton exists at the confirmed path and no existing file was overwritten.

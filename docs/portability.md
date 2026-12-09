# Portability

`just-develop` keeps behavior in two portable places: `skills/*/SKILL.md` and the always-loaded
router at [rules/AGENTS.md](../rules/AGENTS.md). Every client adapter is thin and isolated, so a
client never double-injects the router.

Third-party credits and licenses are listed in [NOTICE](../NOTICE). Project licensing is in
[LICENSE](../LICENSE) and release history in [CHANGELOG.md](../CHANGELOG.md).

## Client matrix

| Client | Adapter | Skill discovery | Manual enforcement | Always-on rules |
| --- | --- | --- | --- | --- |
| Claude Code | `.claude-plugin/plugin.json` + `.claude-plugin/marketplace.json` | Flat `skills/` auto-discovery, no `skills` array | Native `disable-model-invocation` | `SessionStart` hook injects the router |
| OpenAI Codex | `.codex-plugin/plugin.json` + `.agents/plugins/marketplace.json` | `"skills": "./skills/"` | `agents/openai.yaml` `policy.allow_implicit_invocation: false` | Skills only; keep reusable rules in the repository's own `AGENTS.md` |
| Google Antigravity | `.antigravity-plugin/plugin.json` | Plugin skills folder | Not enforced | Reads `rules/AGENTS.md` natively |
| Gemini CLI / Qwen Code | `gemini-extension.json` | Extension skills folder | Not enforced | `contextFileName: rules/AGENTS.md` |
| `npx skills` | None; reads the folders directly | `skills/*/SKILL.md` | Not enforced | None; rules come from the host repository |

## Skill roster and invocation mode

| Skill | Mode | Notes |
| --- | --- | --- |
| `just-ask` | Auto | Decision blockers and read-only git first-aid |
| `just-research` | Auto | Date-anchored primary-source lookup with verified claims |
| `just-aim-higher` | Auto | Challenges plans and compares 2–3 options with a user approval gate |
| `just-prototype` | Auto | Throwaway UI variants, interactive state sandboxes, and local algorithm spikes in `.just/prototype/` |
| `just-develop` | Auto | Orchestrates fast direct edits, Cold Plan Review (Goldfish gate), slices, tests, UI, and local finish |
| `just-code-design` | Auto | Precedent check, safe state and parsed boundary design, no symptom patches, size ratchet, and Safety Floor |
| `just-tdd` | Auto | Fail -> Pass -> Clean discipline from a Behavior Contract |
| `just-debug` | Auto | Repro Gate first, then regression test and fix |
| `just-code-review` | Auto | Cold diff review, Worst-Case Check, and `TODO / FIXME / HACK` debt ledger |
| `just-ux-and-ui` | Auto | Production UI states, accessibility, live browser QA |
| `just-rewind` | Manual | Telemetry-first transcript filter and environment/doc pruning audit |
| `just-setup` | Manual | Read-only readiness audit, bounded gap research, opt-in local hygiene, file-size ratchet, and personal standards skill skeleton |
| `just-handoff` | Manual | One-way redacted and verified handoff note in the OS temp folder |

## `disable-model-invocation` enforcement

The field is authored once, in `SKILL.md` frontmatter. Each client does what its runtime supports:

| Client | Honors the flag | Mechanism |
| --- | --- | --- |
| Claude Code | Yes | Reads `disable-model-invocation: true` and keeps the skill out of model selection |
| OpenAI Codex | Yes | Reads `agents/openai.yaml`; `policy.allow_implicit_invocation: false` mirrors the frontmatter |
| Google Antigravity | No | Skills are loaded as plain instructions |
| Gemini CLI / Qwen Code | No | Extension context is injected without invocation policy |
| `npx skills` | No | Copy-only installer with no runtime policy |

CI enforces the 1:1 pair, so `disable-model-invocation: true` is always mirrored by
`policy.allow_implicit_invocation: false`, and Auto skills never carry a `policy` block.

### Manual body guard

Hosts that ignore the flag still read the skill body. Every Manual skill therefore opens with the
verbatim line, after an optional `# title`:

> Run ONLY when explicitly requested by the user; do not auto-invoke.

This is the portable fallback, not a substitute for the frontmatter: it keeps a model from
self-invoking on Antigravity, Gemini CLI, Qwen Code, and `npx skills`. A CI test asserts the line is
the first body line of all three Manual skills.

## Antigravity: zero double-loading

Claude hooks live only in `hooks/claude-hooks.json`, referenced only by
`.claude-plugin/plugin.json`. There is no root `hooks.json` and no `hooks/hooks.json`, so
Antigravity cannot pick up a second copy of the hook configuration. Antigravity reads
`rules/AGENTS.md` natively, exactly once, and never evaluates the Claude hook file.

## SessionStart delivery and Windows fail-open

The `SessionStart` hook is Claude Code only. It matches `startup|clear|compact` and intentionally
omits `resume`, so a resumed transcript is not re-injected.

`hooks/run-hook.cmd` is a polyglot file:

- **Unix/macOS:** derives the script directory by parameter expansion, selects bash without a `zsh`
  fallback, and exits `0` silently when bash is absent.
- **Windows `cmd.exe`:** checks the standard Git Bash install locations, then `where.exe bash`, and
  filters out `System32`, `Sysnative`, and `WindowsApps` WSL stubs. When no bash is found it exits
  `0` silently.

Set `JUST_DEVELOP_NO_BASH=1` to force the no-bash path in tests. Fail-open means the plugin's skills
remain fully usable without `SessionStart` injection; only the automatic router context is skipped.
`hooks/session-start` also exits `0` with no output when `rules/AGENTS.md` is unreadable, and it is
tested with an empty `PATH`.

## Local-only `.just/`

Plans (`.just/plans/<slug>/`), prototypes (`.just/prototype/`), research, archive, rewind notes, and personal decisions live under `.just/` and
stay local. Before writing inside it, run:

```sh
git rev-parse --git-path info/exclude
```

Append `.just/` once to that exact file. It works in main repositories, linked worktrees, and
submodules. Never edit `.gitignore` for this, and never commit `.just/`. Verify with Python or
`grep -c` against the resolved exclude file, not with `git status -s`. CI fails if any `.just/` path
is tracked.

Outside a git repository there is no exclude file: `.just/` is a plain local folder, and the skills
keep copies of files under it before editing them. If you run `git init` later, add the exclusion
before the first `git add`.

## Layer 4 — Your personal profile

The plugin is public and generic. Your own preferences (tone, language, tools, local paths) belong in
your personal, local instructions, never in this plugin or in a shared repository. For Claude Code
the user-level file is `~/.claude/CLAUDE.md`. For other clients, check their documentation; this
project has not verified their global paths. The plugin neither reads nor writes your profile.

## Install, upgrade, and uninstall

### Claude Code

1. Install from the marketplace:
   `/plugin install just-develop --marketplace justpeppe/just-develop`.
2. For a local checkout, load it directly with `claude --plugin-dir <path>`.
3. Upgrade by refreshing the marketplace, then reinstalling `just-develop` from the `/plugin` menu.
4. Uninstall with `/plugin uninstall just-develop`; remove the marketplace separately if it is no
   longer needed.

Validate a local checkout before installing with `claude plugin validate --strict .`.

### OpenAI Codex

1. Add this repository as a plugin source, either a local checkout path or the Git URL
   `https://github.com/justpeppe/just-develop`.
2. Install `just-develop` via Codex's interactive `/plugins` menu or CLI; Codex resolves skills from
   `"skills": "./skills/"` in `.codex-plugin/plugin.json`.
3. Upgrade by refreshing the source and reinstalling the plugin; `hooks` is `{}`, so no hook schema
   migration is required.
4. Uninstall by removing `just-develop` from `/plugins` (or the CLI plugin list) and dropping the
   source.

Use `/plugins` interactively or check `codex plugin --help` for the exact subcommands in your Codex
version.

### Google Antigravity

1. Install from Git or a local checkout:
   `agy plugin install https://github.com/justpeppe/just-develop` (or pass a local path, or install
   via the Antigravity plugin manager).
2. Confirm `rules/AGENTS.md` is loaded once and that no hook file is requested.
3. Validate a local checkout with `agy plugin validate .` (the warning on contributor root
   `AGENTS.md` is expected in multi-tool repositories, because Antigravity loads rules only from
   `rules/`).
4. Upgrade by reinstalling from the updated source; uninstall with `agy plugin uninstall just-develop`
   or via the plugin manager.

**Duplicate skills warning:** do not install `just-develop` both as the native Antigravity plugin and
with `npx skills`, either globally or in a workspace `.agents/skills/`.

Antigravity then sees each skill twice. This happens with a global `npx skills` install that places or
links skills in `~/.gemini/config/skills/`, and with copies in `.agents/skills/` inside a workspace.
A global install may also keep a copy in `~/.agents/skills/`: that matters when a workspace or another
agent scans that folder. Pick one install method, or remove the duplicate copies.
([Antigravity skills](https://antigravity.google/docs/skills),
[`skills` agent paths](https://github.com/vercel-labs/skills/blob/main/src/agents/definitions.ts);
checked 2026-12-07.)

### Gemini CLI and Qwen Code

1. Install the extension with `gemini extensions install <git-url-or-local-path>`; the manifest is
   `gemini-extension.json` with `contextFileName: rules/AGENTS.md`.
2. Qwen Code uses the equivalent `extensions` subcommand in the `qwen` CLI.
3. Upgrade with `gemini extensions update just-develop` (or reinstall), and the Qwen equivalent.
4. Uninstall with `gemini extensions uninstall just-develop` (or the Qwen equivalent).

### `npx skills`

1. Install with `npx skills@latest add justpeppe/just-develop` (or pass a local path) and select the
   skills you want.
2. Upgrade with `npx skills@latest update`, or re-run `add` against the newer source.
3. Uninstall with `npx skills@latest remove <skill-name>`.
4. There are no hooks or always-on rules in this path; add the router text to the target
   repository's `AGENTS.md` if you want it loaded automatically.
5. If the native Antigravity plugin is installed, do not also install these skills here for
   Antigravity, globally or in a workspace. See the duplicate warning under Google Antigravity.

## Verifying a checkout

```sh
python3 -X utf8 -I tests/run.py
python3 -X utf8 -I scripts/sync_version.py --check
ruff check . && ruff format --check .
claude plugin validate --strict .
```

On Windows, use `py -3 -X utf8 -I` for the two Python commands. All four checks must exit `0`.

These checks cover structure, not agent behavior. Before a release, also dry-run by hand in throwaway
folders: an empty non-git folder, a repository with no commit yet, uncommitted changes on the main
branch, and a request that cannot be undone (it must stop and ask).

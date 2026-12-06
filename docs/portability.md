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
| `just-ask` | Auto | Frontier questions and read-only git first aid |
| `just-research` | Auto | Primary-source lookup with verified claims |
| `just-aim-higher` | Auto | 2–3 option analysis with a user approval gate |
| `just-develop` | Auto | Orchestrates planning, slices, tests, UI, and local finish |
| `just-code-design` | Auto | Module boundaries and the smallest-change ladder |
| `just-tdd` | Auto | RED -> GREEN regression discipline |
| `just-debug` | Auto | Root cause first, then regression test and fix |
| `just-code-review` | Auto | Diff review and repository audit with debt ledger |
| `just-ux-and-ui` | Auto | Production UI states, accessibility, live browser QA |
| `just-rewind` | Manual | Session and agent docs audit |
| `just-setup` | Manual | Read-only repository automation advice, opt-in hygiene |
| `just-handoff` | Manual | One-way redacted handoff note in the OS temp folder |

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

Plans, research, archive, rewind notes, playgrounds, and personal decisions live under `.just/` and
stay local. Before writing inside it, run:

```sh
git rev-parse --git-path info/exclude
```

Append `.just/` once to that exact file. It works in main repositories, linked worktrees, and
submodules. Never edit `.gitignore` for this, and never commit `.just/`. Verify with Python or
`grep -c` against the resolved exclude file, not with `git status -s`. CI fails if any `.just/` path
is tracked.

## Install, upgrade, and uninstall

### Claude Code

1. Install from the marketplace:
   `/plugin install just-develop --marketplace <owner>/<repo>`.
2. For a local checkout, load it directly with `claude --plugin-dir <path>`.
3. Upgrade by refreshing the marketplace, then reinstalling `just-develop` from the `/plugin` menu.
4. Uninstall with `/plugin uninstall just-develop`; remove the marketplace separately if it is no
   longer needed.

Validate a local checkout before installing with `claude plugin validate --strict .`.

### OpenAI Codex

1. Add this repository as a plugin source, either a local checkout path or the Git URL
   `https://github.com/justpeppe/just-develop`.
2. Install `just-develop` from the source list; Codex resolves skills from
   `"skills": "./skills/"` in `.codex-plugin/plugin.json`.
3. Upgrade by refreshing the source and reinstalling the plugin; `hooks` is `{}`, so no hook schema
   migration is required.
4. Uninstall by removing `just-develop` from the plugin list and dropping the source.

Use `codex plugin --help` for the exact subcommand names in your Codex version.

### Google Antigravity

1. Install the repository as a plugin from the Antigravity plugin manager, using the local folder or
   the repository URL.
2. Confirm `rules/AGENTS.md` is loaded once and that no hook file is requested.
3. Upgrade by replacing the installed plugin folder or re-pulling the source.
4. Uninstall from the plugin manager.

### Gemini CLI and Qwen Code

1. Install the extension with `gemini extensions install <git-url-or-local-path>`; the manifest is
   `gemini-extension.json` with `contextFileName: rules/AGENTS.md`.
2. Qwen Code uses the equivalent `extensions` subcommand in the `qwen` CLI.
3. Upgrade with `gemini extensions update just-develop` (or reinstall), and the Qwen equivalent.
4. Uninstall with `gemini extensions uninstall just-develop` (or the Qwen equivalent).

### `npx skills`

1. Install with `npx skills@latest add <path-or-owner/repo>` and select the skills you want.
2. Upgrade with `npx skills@latest update`, or re-run `add` against the newer source.
3. Uninstall with `npx skills@latest remove <skill-name>`.
4. There are no hooks or always-on rules in this path; add the router text to the target
   repository's `AGENTS.md` if you want it loaded automatically.

## Verifying a checkout

```sh
python3 -X utf8 -I tests/run.py
python3 -X utf8 -I scripts/sync_version.py --check
ruff check . && ruff format --check .
claude plugin validate --strict .
```

On Windows, use `py -3 -X utf8 -I` for the two Python commands. All four checks must exit `0`.

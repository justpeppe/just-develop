# just-develop

Cross-agent engineering workflow for **Claude Code**, **Codex**, and **Antigravity**: ask, plan, build, test, review, and ship or hand off cleanly.

## 30-Second Install

Pick one install method per client (installing both a plugin and loose skills duplicates every skill).

- **Claude Code:**
  ```sh
  /plugin install just-develop --marketplace justpeppe/just-develop
  ```
  Or in two steps:
  ```sh
  claude plugin marketplace add https://github.com/justpeppe/just-develop
  claude plugin install just-develop
  ```
- **Codex:**
  ```sh
  codex plugin marketplace add https://github.com/justpeppe/just-develop
  codex plugin add just-develop
  ```
- **Antigravity:**
  - **Antigravity 2.0 UI:** open the **Plugins** panel and install from `https://github.com/justpeppe/just-develop`.
  - **Antigravity CLI** (if `agy` is not on `PATH`, call `~/.gemini/bin/agy` on macOS/Linux):
    ```sh
    agy plugin install https://github.com/justpeppe/just-develop
    ```
    To update via CLI:
    ```sh
    agy plugin uninstall just-develop && agy plugin install https://github.com/justpeppe/just-develop
    ```
- **Any client (editable skill files):**
  ```sh
  npx skills@latest add justpeppe/just-develop
  ```

For contributor setup and local git hooks, see [SETUP.md](SETUP.md).

## How It Works

Start with `/just-ask` (or state your goal directly). Tasks route automatically:

- **Direct track:** clear fixes stay in one chat (5-line plan, approve, implement, full-suite check, `/just-ship`).
- **Guided Plan track:** novel or multi-slice work goes through `just-develop` (`just-aim-higher` prior art, `.just/<slug>/plan.md` + optional `tasks/`, plan review, isolated workers, fresh-context `just-review`, `/just-ship`).
- **Handover vs Orchestration:** active subagents report back inside `just-develop` / `just-review`; switching sessions, clients, or teammates uses `/just-handoff` (fire-and-forget note in `$TMPDIR`).

## Skills (v1)

| Skill | Invocation | Purpose |
|---|---|---|
| `just-ask` | Auto | Front door: clarifying rounds, plain-word explanations, read-only Git First-Aid, routing |
| `just-research` | Auto | Background primary-source research saved with `Verified: YYYY-MM-DD` citations |
| `just-develop` | Auto | Direct vs Guided Plan (`.just/<slug>/plan.md` + optional `tasks/`), worker orchestration, verify |
| `just-aim-higher` | Auto | Prior-art survey, mature packages, and 2–3 options with outside judges |
| `just-code-design` | Auto | 6-step smallest-change ladder, domain-named files, `shortcut:` debt markers |
| `just-test-driven-development` | Auto | Seam-first Red-Green-Refactor on non-trivial invariants |
| `just-ux-and-ui` | Auto | WCAG 2.2 AA, latency limits, and 4-state UI checklist |
| `just-debug` | Auto | Fast red repro, 3–5 falsifiable hypotheses, `[DEBUG-xxxx]` probes, 3-fix breaker |
| `just-review` | Auto | Fresh-context 2-axis diff review, repo audit, and `shortcut:` debt ledger |
| `just-ship` | Auto | Full-suite gate, `.just/` archive reminder, risk-aware PR, 3 manual git choices |
| `just-setup` | Manual | Optional per-repo setup, `.just/` exclusion, pre-commit, and client manifests |
| `just-handoff` | Manual | One-way session transfer in `$TMPDIR` with secret redaction |
| `just-create` | Manual | Create a skill, rule, hook, or script following `SOURCES.md` and budgets |
| `just-prototype` | Manual | Throwaway logic HTML or visual UI exploration in `.just/playground/` |
| `just-retro` | Manual | Environment-first retrospective prioritizing deterministic checks |

## Layout

| Path | Purpose |
|---|---|
| [`rules/AGENTS.md`](rules/AGENTS.md) | Compact plugin rules (non-invasive, additive only) |
| `examples/personal-config/` | Optional personal config example (`flow.md`, `shared/`, `personal/`, `profiles/`) for a separate personal repo |
| `skills/` | All 15 v1 `just-*` skills |
| [`hooks.json`](hooks.json), [`hooks/guardrail.py`](hooks/guardrail.py), `hooks/guardrail_lib/`, `hooks/git/` | Best-effort `PreToolUse` filter (git, hook overrides, secrets, large `.jsonl`) for Antigravity, Claude Code, and Codex, plus git hooks |
| [`scripts/`](scripts/check_token_cap.py) | 5,000-token staged-file cap (`check_token_cap.py`) and Changesets version/manifest checks |
| `.claude-plugin/`, `.codex-plugin/`, `.antigravity-plugin/` | Per-client plugin manifests |
| `tests/` | Modular verification suite (`python -X utf8 -I tests/run.py`) |
| [`SOURCES.md`](SOURCES.md), [`DECISIONS.md`](DECISIONS.md) | Dated primary sources and architectural decision log |

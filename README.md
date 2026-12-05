# just-develop

Cross-agent engineering workflow for **Claude Code**, **Codex**, and **Antigravity**: ask, design, build in vertical tickets, test, review, and ship or hand off cleanly.

## 30-Second Install

Pick one install method per client (installing both a plugin and loose skills duplicates every skill).

- **Claude Code:**
  ```sh
  claude plugin marketplace add <repo-url>
  claude plugin install just-develop
  ```
- **Codex:**
  ```sh
  codex plugin marketplace add <repo-url>
  codex plugin add just-develop
  ```
- **Antigravity:**
  ```sh
  agy plugin install <repo-url>
  ```
- **Any client (editable skill files):**
  ```sh
  npx skills@latest add <owner>/just-develop
  ```

For contributor setup, local git hooks, and optional Claude-to-Antigravity rule syncing, see [SETUP.md](SETUP.md).

## How It Works

Start with `/just-ask` (or state your goal directly). Tasks route automatically:

- **Direct track:** clear fixes stay in one chat (5-line plan, approve, implement, full-suite check, `/just-ship`).
- **Spec track:** novel or multi-slice work goes through `just-develop` (`just-aim-higher` prior art, `.just/<slug>/spec.md`, Senior Gate, vertical tickets, Gate 1, orchestrated workers, Gate 2, `/just-ship`).
- **Handover vs Orchestration:** active subagents report back inside `just-develop` / `just-review`; switching sessions, clients, or teammates uses `/just-handoff` (fire-and-forget note in `$TMPDIR`).

## Skills (v1)

| Skill | Invocation | Purpose |
|---|---|---|
| `just-ask` | Auto | Front door: clarifying rounds, plain-word explanations, read-only Git First-Aid, routing |
| `just-develop` | Auto | Direct vs Spec track, `.just/` specs & tickets, Senior Gate, worker orchestration, verify |
| `just-aim-higher` | Auto | Prior-art survey, mature packages, and 2–3 options with outside judges |
| `just-code-design` | Auto | 6-step smallest-change ladder, domain-named files, `shortcut:` debt markers |
| `just-test-driven-development` | Auto | Seam-first Red-Green-Refactor on non-trivial invariants |
| `just-ux-and-ui` | Auto | WCAG 2.2 AA, latency limits, and 4-state UI checklist |
| `just-debug` | Auto | Fast red repro, 3–5 falsifiable hypotheses, `[DEBUG-xxxx]` probes, 3-fix breaker |
| `just-review` | Auto | Fresh-context 2-axis diff review, repo audit, and `shortcut:` debt ledger |
| `just-ship` | Auto | Full-suite gate, `.just/` archive reminder, risk-aware PR, 3 manual git choices |
| `just-setup` | Manual | Optional per-repo setup, `.just/` exclusion, user profile (`junior`/`standard`/`expert`) |
| `just-handoff` | Manual | One-way session transfer in `$TMPDIR` with secret redaction |
| `just-create` | Manual | Create a skill, rule, hook, or script following `SOURCES.md` and budgets |
| `just-retro` | Manual | Environment-first retrospective prioritizing deterministic checks |

## Layout

| Path | Purpose |
|---|---|
| [`rules/AGENTS.md`](rules/AGENTS.md) | Compact plugin rules (non-invasive, additive only) |
| `examples/personal-config/` | Optional personal config example (`flow.md`, `shared/`, `personal/`, `profiles/`) for a separate personal repo |
| `skills/` | All 13 v1 `just-*` skills |
| [`hooks/guardrail.py`](hooks/guardrail.py), `hooks/git/` | Best-effort `PreToolUse` filter (git, hook overrides, secrets, large `.jsonl`) and git hooks |
| `.claude-plugin/`, `.codex-plugin/`, `.antigravity-plugin/` | Per-client plugin manifests |
| `tests/` | Modular verification suite (`python -X utf8 -I tests/run.py`) |
| [`SOURCES.md`](SOURCES.md), [`DECISIONS.md`](DECISIONS.md) | Dated primary sources and architectural decision log |

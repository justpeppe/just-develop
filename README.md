<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/header-light.svg">
    <img alt="just-develop — Cross-agent engineering workflow" src="assets/header-light.svg" width="100%">
  </picture>
</p>

# just-develop

A lightweight, cross-agent engineering workflow built around **9 Auto skills**, **3 Manual skills**, and one compact router (`rules/AGENTS.md`).

`just-develop` clarifies ambiguous requirements, compares architectural options before committing to code, audits plans with fresh-context Goldfish review, enforces TDD and root-cause debugging, and finishes branches cleanly on your local machine — without hidden `PreToolUse` blocking hooks or noisy `.just/` commits.

---

## Install (30 Seconds)

Pick one installation method per coding agent (installing twice loads duplicate skills).

<details>
<summary><strong>Claude Code</strong></summary>

Install directly from this repository's marketplace:

```bash
/plugin install just-develop --marketplace justpeppe/just-develop
```

Or add the marketplace and install in two steps:

```bash
/plugin marketplace add justpeppe/just-develop
/plugin install just-develop@just-develop
```

</details>

<details>
<summary><strong>OpenAI Codex</strong></summary>

Install via Codex plugin discovery from this repository (`.codex-plugin/plugin.json` and `.agents/plugins/marketplace.json`), or copy `skills/` into your Codex skills directory.

</details>

<details>
<summary><strong>Google Antigravity</strong></summary>

```bash
agy plugin install https://github.com/justpeppe/just-develop
```

Antigravity loads `rules/AGENTS.md` natively without triggering Claude's `hooks/claude-hooks.json`.

</details>

<details>
<summary><strong>Gemini CLI</strong></summary>

```bash
gemini extensions install https://github.com/justpeppe/just-develop
```

`gemini-extension.json` loads `rules/AGENTS.md` automatically as extension context.

</details>

<details>
<summary><strong>Any other agent (<code>npx skills</code>)</strong></summary>

```bash
npx skills@latest add justpeppe/just-develop
```

Works across Cursor, OpenCode, Windsurf, Amp, and other `agentskills.io`-compatible tools.

</details>

---

## The 12 Skills

### 9 Auto Skills (Model-Invoked)

You do not need slash commands for these — the router selects the right skill automatically from your request (while answering plain conceptual Q&A and tiny `<= 3`-file mechanical edits directly).

| Skill | When it activates |
|---|---|
| `just-ask` | Clarifies vague goals with frontier questions or gives read-only git first-aid. |
| `just-research` | Inspects unfamiliar external APIs, standards, or specs using primary sources only. |
| `just-aim-higher` | Builds a Prior-Art Matrix and stops for approval across 2–3 architectural options. |
| `just-develop` | Triages spikes, direct edits, guided plans (Goldfish gate), migrations, and local branch finish. |
| `just-code-design` | Applies the 6-step smallest-change ladder, seam extraction, and `<= 20,000 B` file bounds. |
| `just-tdd` | Drives RED -> GREEN -> Refactor tests from a pre-code Test Spec and Test Oracle. |
| `just-debug` | Proves root cause with tight reproduction loops and `[DEBUG-xxxx]` probes before fixing. |
| `just-code-review` | Runs 2-axis fresh-context diff review and repo `shortcut:` debt audits. |
| `just-ux-and-ui` | Audits production UI states, WCAG 2.2 AA contrast, keyboard navigation, and live flows. |

### 3 Manual Skills (Explicit Slash Invocation Only)

Invoke these explicitly with `/<name>` — never auto-invoked by the model:

| Skill | Purpose |
|---|---|
| `/just-setup` | Inspects repository tooling read-only (`<= 8` suggestions) and optionally updates local `.git/info/exclude` or additive docs. |
| `/just-rewind` | Audits session transcripts and rules/docs for friction and routes fixes to deterministic checks. |
| `/just-handoff` | Writes a secret-redacted one-way handoff note in the OS temp folder (`path:lines` pointers only). |

---

## Local State & Credits

- **Strictly local `.just/`:** Working plans, research notes, playgrounds, and personal decision notes live under `.just/` and stay excluded solely in your local `.git/info/exclude` — never committed to shared repositories.
- **No default blocking guardrails:** `just-develop` ships zero blocking `PreToolUse` hooks by default; opt-in local guardrails remain optional recommendations inside `/just-setup`.
- **Credits & licenses:** See [NOTICE](NOTICE) for third-party inspirations and attributions.

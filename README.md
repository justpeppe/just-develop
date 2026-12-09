<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/header-light.svg">
    <img alt="just-develop — Cross-agent engineering workflow" src="assets/header-light.svg" width="100%">
  </picture>
</p>

# just-develop

Tell your coding agent what you want in your own words. `just-develop` helps it work the way a careful senior engineer would.

- No commands to memorize for everyday work: just describe the goal.
- It asks only when a choice is really yours, or a step cannot be undone.
- It explains in plain language, at your level.
- Before bigger work it shows what you will get, with examples, and waits for your yes.
- It checks its own work and says honestly what it did not check.
- It does what you asked, and only mentions other improvements.
- It works with or without git, and with or without automated tests.
- Its working notes stay on your computer.

**Example: a weekly meal planner, starting from an empty folder**

1. **You:** "Make me a small app to plan this week's dinners."
2. **It asks, once:** "Should it run in your browser and remember the week on this computer? Say ok, or tell me otherwise." It also offers to keep a history so changes can be undone.
3. **It shows the plan:** "Add *pasta* to Monday -> Monday shows pasta. Close and reopen -> still there." You say ok.
4. **It builds and reports:** what works, how it was checked, what was not checked, and what to try yourself.

*Illustration of the intended flow; exact wording and questions vary by agent.*

### Under the hood (for developers)

**10 Auto skills**, **3 Manual skills**, and one compact router (`rules/AGENTS.md`). The workflow resolves decision blockers, compares options and challenges plans before building, explores UI or state ideas in isolated throwaway prototypes, runs a Cold Plan Review (Goldfish gate), delegates heavy reading to fresh-context workers when the host has them, applies contract-first TDD and root-cause debugging, reviews the actual diff, and verifies locally on your computer without noisy remote CI workflows or `.just/` commits.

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

## The 13 Skills

### 10 Auto Skills (Model-Invoked)

You do not need slash commands for these — the router selects the right skill automatically from your request (it answers plain conceptual questions and makes zero-behavior edits such as typos, wording, comments, or formatting directly; any new code or file, behavior change, or deletion goes through a skill first, and it asks before touching files when any part of a request is destructive, irreversible, or unclear).

| Skill | When it activates |
|---|---|
| `just-ask` | Resolves concrete decision blockers before coding or gives read-only git first-aid. |
| `just-research` | Checks news, releases, APIs, and specs against dated primary sources, and says whether you need to act. |
| `just-aim-higher` | Challenges plans and compares 2–3 architectural options before building. |
| `just-prototype` | Builds fast throwaway UI variants (`?v=1|2|3`), interactive state sandboxes, or local algorithm spikes in `.just/prototype/`. |
| `just-develop` | Runs fast direct edits on clear tasks or guided plans (Cold Plan Review / Goldfish gate), migrations, script-backed verification, and local finish. |
| `just-code-design` | Judges the existing pattern first, models safe states and parsed boundaries, blocks symptom patches, ratchets files at `20,000 B`, and marks `TODO:` tradeoffs. |
| `just-tdd` | Drives Fail -> Pass -> Clean tests from a pre-code Behavior Contract and independent Source of truth. |
| `just-debug` | Proves root cause with a Repro Gate and clean temporary boundary logs before fixing. |
| `just-code-review` | Leads with a plain summary; 1-2 cold diff passes (with Worst-Case Check) and repo `TODO / FIXME / HACK` audits. |
| `just-ux-and-ui` | Audits production UI states, WCAG 2.2 AA contrast, keyboard navigation, optional web guidance (consent first), and live flows. |

### 3 Manual Skills (Explicit Slash Invocation Only)

Invoke these explicitly with `/<name>` — never auto-invoked by the model:

| Skill | Purpose |
|---|---|
| `/just-setup` | Read-only local readiness audit (`<= 6` suggestions, zero-jargon plain output, local-first checks), optional gap research, opt-in hygiene, and an opt-in personal `coding-standards` skill skeleton. |
| `/just-rewind` | Streams telemetry-first log filters and audits Context Waste, Workflow Friction, and Doc Pruning. |
| `/just-handoff` | Drafts, redacts, and verifies a one-way handoff note in the OS temp folder, with verified pointers; works outside git too. |

---

## Local State, Web Guidance & Credits

- **Strictly local `.just/`:** Working plans (`.just/plans/<slug>/`), research notes, prototypes (`.just/prototype/<slug>/`), and personal decision notes live under `.just/` and stay excluded solely in your local `info/exclude` resolved via `git rev-parse --git-path info/exclude` — never committed to shared repositories and never added to `.gitignore`. Outside git there is nothing to exclude: `.just/` is a plain folder that also holds baseline copies of files taken before they are edited.
- **Local-first checks & minimal remote CI:** `just-develop` runs tests, linters, and checks locally on your computer instead of adding noisy remote CI workflows (keeping remote automation minimal, such as releases).
- **Optional `modern-web-guidance`:** If you install Chrome's `modern-web-guidance` plugin alongside `just-develop`, UI skills (`just-ux-and-ui` and `just-prototype`) ask once in plain language before calling it so your pages use modern native browser features instead of older hacks — disclosing that it downloads an npm tool and sends short search phrases to Google (opt out with `DISABLE_TELEMETRY=1`). If you decline, work offline, or omit it, `just-develop` falls back cleanly to native Baseline HTML/CSS/JS. *(Note: if the external skill triggers before `just-develop` on a host, its own invocation runs directly.)*
- **No default blocking guardrails:** `just-develop` ships zero blocking `PreToolUse` hooks by default; the one local guardrail on offer, the `/just-setup` file-size ratchet (a git `pre-commit`), is installed only after you say yes.
- **Portability & host notes:** See [docs/portability.md](docs/portability.md) for cross-client matrices, host behavior, and upgrade/uninstall steps.
- **Credits & licenses:** See [NOTICE](NOTICE) for third-party MIT notices, inspirations, and attributions.

---
name: just-prototype
description: "Use when building a throwaway UI layout, interactive state sandbox, or algorithm script to answer a question before real code."
---

# just-prototype

Build fast, throwaway explorations to test an idea, state flow, or visual layout before touching production code.

## Rules & Isolation

- **Visual-first start:** Show something working fast without interrogating the user. Ask at most one short, plain-language question only if the goal is genuinely unclear; otherwise pick sensible defaults and build immediately.
- **Skip & promotion guard:** Skips `just-tdd`, `just-ux-and-ui`, and `just-code-design`. Never copy prototype code directly into production — **Promote** always means rebuilding cleanly from scratch via `just-develop`.
- **No-re-entry guard:** If another skill called this one, return to it instead of calling it again.
- **Default isolation (`.just/prototype/<slug>/`):** Create only new throwaway files inside `.just/prototype/<slug>/`. Inside git, ensure `.just/` appears once in `git rev-parse --git-path info/exclude` before writing; outside git, treat it as a plain local folder with no baseline copy needed. Never edit production files and never commit `.just/`.
- **Optional branch isolation (`prototype/<slug>`):** Use ONLY on an explicit user yes AND a clean `git status --porcelain` working tree AND neither non-git nor unborn/detached `HEAD`. Record the original branch first; keep commits local to `prototype/<slug>` only if explicitly confirmed; **never merge** a prototype branch. Switch back to the original branch cleanly; **Discard** requires an explicit user yes naming the exact folder or branch before deleting it.

## Mode 1 — UI & Layout Variants

- Build a single zero-build HTML file at `.just/prototype/<slug>/index.html` containing 3 genuinely distinct layouts or directions (different structure, visual hierarchy, and layout rhythm — never minor color swaps).
- Include a compact fixed bottom switcher bar and `?v=1|2|3` URL support so the user can flip between variants directly in a browser.
- **Optional external web guidance:** If a `modern-web-guidance` skill is listed in your host client, ask once in plain language before calling it, naming both facts: it downloads an npm tool and sends short search phrases to Google (opt out with `DISABLE_TELEMETRY=1`). If the user says no, stays silent, the skill is absent, or the run is offline or times out, write native Baseline HTML/CSS/JS instead and report `Not checked: modern-web-guidance not used`. Never force heavy fallbacks onto a throwaway mock.

## Mode 2 — Interactive Logic & State Sandbox

- Build a standalone zero-build `.just/prototype/<slug>/index.html` sandbox to exercise tricky state transitions, validation rules, or user flows by hand before writing repo code.
- Include a live state-inspector panel, clickable triggers for every transition and edge case (empty, loading, error, retry, edge states), a free-play view, and a guided walkthrough tab.

## Mode 3 — Algorithmic & Scientific Prototype

- Write a focused local throwaway script under `.just/prototype/<slug>/` and run it locally on the user's computer (preferring the project's active or repo `.venv` / `uv run`, else `py -3` on Windows or `python3` on POSIX) before engineering a full module.
- Use explicit tolerances, fixed random seeds, and reproducible inputs, printing the exact command and measured output (never estimating results mentally).

## Done when

- The prototype runs locally under `.just/prototype/<slug>/` (or an explicit-yes `prototype/<slug>` branch) with zero edits to production files.
- Any unverified check or skipped external tool is listed honestly under `Not checked`.
- One plain-language closing message asks whether the user wants to **Keep** the sandbox as-is, **Discard** it (explicit yes naming the folder or branch), or **Promote** it via a clean `just-develop` implementation.

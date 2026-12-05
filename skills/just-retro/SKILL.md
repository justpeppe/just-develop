---
name: just-retro
description: Session retrospective with engineering checklist, cited primary sources, and deterministic fixes (linters, tests, pre-commit) before rules.
disable-model-invocation: true
---

# just-retro

Inspect the current session or recent session logs (up to the last 5–10 logs if provided; ask for paths when needed). For `.jsonl` logs over 100 KB, inspect via `python -X utf8 -I` or `<= 100`-line `StartLine`/`EndLine` slices so `guardrail.py` is not tripped.

## Navigation, docs, and engineering checklist

Include a **Sources** table (`Finding | Primary Source (URL or file:symbol) | Verified`) — cite real evidence:
1. **Repo navigation & stale docs:** Where did the agent search too long, hit misleading docs, or miss a nested `AGENTS.md` / `CLAUDE.md`?
2. **Tool & token economy:** Did oversized files (> 5,000 tokens), bloated context, or noisy probes waste turns?
3. **Language, safety & complexity:** Do naming, `with` context managers, bounded reads, and function complexity (`C901 <= 12`) hold under the stack's strict linter?

## Route fixes to the earliest layer

1. Mechanical check: compiler, strict linter (`ruff`, `eslint`, `tsc`), formatter, or `pre-commit` hook.
2. Automated test or `hooks/guardrail.py` rule.
3. On-demand skill or reviewer-only guidance (for judgement rules that cannot be linted).
4. Always-loaded rule only as a last resort (`AGENTS.md` / `rules/AGENTS.md` within budget).

Flag any stale doc or redundant/no-op rule for removal.

---
name: just-create
description: Use when creating or editing a skill, rule, hook, or workflow in just-develop.
disable-model-invocation: true
---

# just-create

Pick the artifact type before writing:
- Skill (`skills/<name>/SKILL.md`): trigger-only `"Use when..."` `description <= 250 B`; add `disable-model-invocation: true` for manual commands.
- Rule (`rules/AGENTS.md` or `AGENTS.md`): keep only rules not enforceable by a linter, hook, or test, and stay within `tests/` line budgets.
- Hook (`hooks/guardrail.py` or `hooks/git/`): add paired allow/deny cases in `tests/`.
- Script (`scripts/`): cross-platform Python (`utf8`, no machine paths or secrets).

Follow five authoring rules: use trigger-only descriptions without summarizing steps, state instructions positively, disclose bulky reference material out of line, end sequences with binary completion criteria, and prune no-ops. Record primary sources with date and license in `SOURCES.md`, rewrite in your own words, keep one canonical home per rule, and run the checks in `AGENTS.md` (`exit 0`).

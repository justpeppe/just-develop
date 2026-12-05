---
name: just-create
description: Create a new skill, rule, hook, or workflow in just-develop following writing-for-agents, SOURCES.md attribution, and tests/run.py budgets.
disable-model-invocation: true
---

# just-create

Pick the artifact type before writing:
- Skill (`skills/<name>/SKILL.md`): `description <= 250 B`; add `disable-model-invocation: true` for manual commands.
- Rule (`rules/AGENTS.md` or `AGENTS.md`): must pass rule-intake (not enforceable by a linter/hook/test) and stay within `tests/run.py` budgets.
- Hook (`hooks/guardrail.py` or `hooks/git/`): add paired allow/deny cases in `tests/`.
- Script (`scripts/`): cross-platform Python (`utf8`, no machine paths or secrets).

Record primary sources with date and license in `SOURCES.md`, rewrite in your own words without AI boilerplate, keep one canonical home per rule, and run the checks in `AGENTS.md` (`exit 0`).

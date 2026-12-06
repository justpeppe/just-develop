---
name: just-code-design
description: "Use when shaping module boundaries, public interfaces, or splitting oversized or multi-responsibility files."
---

# just-code-design

Pick the smallest complete change. Stop at the first rung that fully solves the problem.

## Smallest-Change Ladder
1. Skip or delete.
2. Reuse existing repo code.
3. Use stdlib or framework built-ins.
4. Mature dependency (`Call the Skill tool with "just-aim-higher"` to choose).
5. Inline simple logic (fewer than 2 callers).
6. Deep module behind a narrow seam (2+ real callers: the Seam Rule).

## Rules
- Surgical changes: touch only what the task needs.
- Deletion Test: if deleting or inlining a helper breaks nothing, remove it.
- Name files by domain. No vague `utils` or `helpers`.
- Safety Floor: timeouts on network and subprocess calls, bounded reads, `with` context managers, atomic temp-write then replace.
- Mark intentional simplicity debt inline: `shortcut: <limit>, <upgrade trigger>`.
- Hard cap: every file `<= 20,000 B`. Split by responsibility before exceeding it.

## Done when
The smallest complete rung holds, the Safety Floor passes, and every edited file is `<= 20,000 B`.

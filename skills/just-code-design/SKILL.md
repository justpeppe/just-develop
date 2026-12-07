---
name: just-code-design
description: "Use when shaping module boundaries or public interfaces, naming new units, or splitting oversized or mixed-purpose files."
---

# just-code-design

Keep the architecture minimal and explicit. Build only the boundary the problem genuinely requires.

## Four Design Principles
1. **Reuse before writing:** delete unneeded code first; prefer existing repo modules, stdlib, or framework built-ins. Use `Call the Skill tool with "just-aim-higher"` before adding a third-party dependency.
2. **Keep logic inline until 2+ real callers:** leave simple single-use logic inline; extract a dedicated module behind a narrow boundary only when multiple real call sites share the responsibility.
3. **Name by domain, change surgically:** touch only what the task needs, avoid vague `utils` or `helpers` filenames, and apply the Deletion Test (if removing or inlining a helper breaks nothing, delete it).
4. **Safety Floor and 20 KB cap:** enforce timeouts on network and subprocess calls, bounded reads, `with` context managers, atomic temp-write then replace, and keep every file `<= 20,000 B` (split by responsibility before exceeding it).

## Documenting simplicity tradeoffs
Mark an intentional simplicity compromise with a standard `TODO:` comment naming the current limit and the condition that triggers replacement (for example: `# TODO: single-process cache; replace with Redis when a second writer appears`). Avoid custom or invented comment tags.

## Done when
The design follows all four principles, passes the Safety Floor, and leaves every edited file `<= 20,000 B`.

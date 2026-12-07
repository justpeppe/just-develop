---
name: just-code-design
description: "Use when shaping module boundaries or public interfaces, naming new units, or splitting oversized or mixed-purpose files."
---

# just-code-design

Keep the architecture minimal and explicit. Build only the boundary the problem genuinely requires.

## Find and judge the precedent first
Before adding anything, search the repo for existing symbols that already do it, and read the closest one. Judge it: a precedent that is broken or patched is not a template. Follow the directory's namespace and file-naming conventions. Say which pattern you follow (code pointer), or that the design is new and settle it with `Call the Skill tool with "just-aim-higher"`.

Before creating or naming a unit, answer `references/conventions-gate.md` yourself.

## Four Design Principles
1. **Reuse before writing:** delete unneeded code first; prefer existing repo modules, stdlib, or framework built-ins. Use `Call the Skill tool with "just-aim-higher"` before adding a third-party dependency.
2. **Keep logic inline until 2+ real callers:** leave simple single-use logic inline; extract a dedicated module behind a narrow boundary only when multiple real call sites share the responsibility.
3. **Name by domain, change surgically:** touch only what the task needs, avoid vague `utils` or `helpers` filenames, and apply the Deletion Test (if removing or inlining a helper breaks nothing, delete it).
4. **Safety Floor:** enforce timeouts on network and subprocess calls, bounded reads, `with` context managers, and atomic temp-write then replace.

## No symptom patches
Extend through a generic seam at the origin of the behavior. Do not add:
- silent `if nil` (or null) early returns that hide why the value is missing;
- sleeps or delays to fix ordering;
- `skipNext`-style one-shot flags;
- swallowed exceptions;
- `A -> B -> C` pass-through wrappers;
- special-case branches inside core logic.

If the origin fix is larger than the task, say so in one line and wait for approval.

## One responsibility and file size
- A module's job can be described without "and". Split by domain, never by line count.
- New files stay `<= 20,000 B`. Do not push an under-cap file over it. Do not materially grow (by more than 1,000 B in one change) a legacy file already over it: propose an extraction, report the debt, and never split it unasked.
- Preserve each existing file's encoding, BOM, and line endings.

## Simplification Gate (before each commit)
Ask yourself: What can be deleted with nothing breaking? Does any new layer have only one caller? Would a newcomer find this where they expect it?

## Documenting simplicity tradeoffs
Mark an intentional simplicity compromise with a standard `TODO:` comment naming the current limit and the condition that triggers replacement (for example: `# TODO: single-process cache; replace with Redis when a second writer appears`). Avoid custom or invented comment tags.

## Done when
The design passes the principles, the patch list, the Safety Floor, and the Simplification Gate, and no file crossed or materially grew past `20,000 B`.

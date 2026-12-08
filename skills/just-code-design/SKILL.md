---
name: just-code-design
description: "Use when shaping module boundaries, state models or public interfaces, naming units, or splitting oversized or mixed files."
---

# just-code-design

Keep the architecture minimal and explicit. Build only the boundary the problem genuinely requires.

## Find and judge the precedent first
Before adding anything, search the repo for existing symbols that already do it, and read the closest one. Judge it: a precedent that is broken or patched is not a template. Follow the directory's namespace and file-naming conventions. Say which pattern you follow (code pointer), or that the design is new and settle it with `Call the Skill tool with "just-aim-higher"`.

Before creating or naming a unit, answer `references/conventions-gate.md` yourself.

## Data and state
- Model valid states via narrow types or discriminated unions instead of boolean flags or `null + status` pairs (Make Illegal States Unrepresentable).
- Parse untrusted inputs once into invariant-holding types at boundaries instead of re-checking raw dicts or strings inside core logic (Parse, Don't Validate).
- Keep business rules pure and deterministic; push network, disk, clock, and randomness I/O to a thin outer shell for mock-light tests (Pure Core / Imperative Shell).

## Boundaries and change
- Delete unused code first; prefer repo code, stdlib, or built-ins, and use `Call the Skill tool with "just-aim-higher"` before adding a dependency (Reuse before writing).
- Keep single-use logic inline until 2+ callers share a change axis, unless a small helper genuinely isolates an I/O boundary or invariant (YAGNI & AHA).
- Expose small public interfaces hiding internal setup, invariants, and cleanup instead of leaking flags or caller rituals (Deep Modules).
- Name units by domain (no `utils`/`helpers`). Check `git log` and callers before deleting pre-existing code (Chesterton's Fence); delete new helpers if inlining breaks nothing (Deletion Test).

## Cost and safety
- Fix algorithmic bottlenecks (`O(N^2)` loops, N+1 queries, unbounded buffers) upfront; micro-optimize only after local profiling proves a hotspot (Measure Before Optimizing).
- Enforce network/subprocess timeouts, bounded reads, `with` context managers, and atomic temp-write then replace (Safety Floor).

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

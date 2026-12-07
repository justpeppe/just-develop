# One-way migration (Track 4)

For any task marked `Reversible: no`: data or schema changes, public API removal, irreversible external effects.

## Expand->Migrate->Contract
Plan each phase as its own slice with its own `Verify:` command.

1. **Expand:** add the new path (column, endpoint, format) alongside the old one. Backward compatible; old callers keep working. Ship and verify.
2. **Migrate:** move data and callers to the new path. Make it idempotent and resumable; verify counts or checksums before and after. Keep a rollback or backup step ready.
3. **Contract:** remove the old path only after nothing reads it. This is the single irreversible step; ask for explicit user confirmation first.

## Rules
- Mark Expand and Migrate `Reversible: yes` when truly undoable; mark Contract `Reversible: no`.
- Every `Reversible: no` task is `Review: standard` and gets a `Worst-Case Check` review from `just-code-review`.
- Rehearse on a copy or fixture before touching real data.
- Before Migrate touches real data, get a fresh read-only check (backup restorable, counts or checksums recorded, target correct) from a clean-context reviewer or, failing that, state it was not independent.
- Never combine phases in one commit.

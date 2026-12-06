---
name: just-tdd
description: "Use when implementing a logic slice inside just-develop or just-debug, or when asked for TDD or regression tests."
---

# just-tdd

**Iron Law #1:** write production code only after a failing RED test.

## Test Spec (before any test)
State three things:
- **Seam:** the public boundary under test.
- **Cases:** concrete `input -> output` pairs.
- **Test Oracle:** an independent source of truth (requirement, contract, RFC, reference output), never inferred from code already written.

## Loop
1. Write the minimal RED test through the Seam.
2. Run it; confirm it fails for the expected reason.
3. Write the minimal GREEN code. No refactoring between RED and GREEN.
4. Refactor only after GREEN, re-running tests.

Mock external boundaries only. See `references/good-tests.md` for test quality rules.

## Fresh Test Author (optional)
On `Review: standard` work, dispatch a Test Author subagent from the Test Spec alone, with no implementation code in its context.

Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.

## Done when
All Test Spec invariants pass real Seam tests, with zero tautological or mock-only tests.

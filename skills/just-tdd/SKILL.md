---
name: just-tdd
description: "Use when implementing a logic slice inside just-develop or just-debug, or when asked for TDD or regression tests."
---

# just-tdd

**Rule:** write production code only after a failing behavior test.

## Behavior Contract (before any test)
State three things:
- **Boundary:** the public boundary under test.
- **Cases:** concrete `input -> output` pairs.
- **Source of truth:** an independent reference (requirement, contract, RFC, reference output), never inferred from code already written.

## Loop: Fail -> Pass -> Clean
1. Write the minimal failing test through the Boundary.
2. Run it and confirm it fails for the expected reason.
3. Write the minimal code to make the test pass. Do not refactor before the test passes.
4. Clean up structure only while tests pass, re-running the suite after each change.

Mock external boundaries only. See `references/good-tests.md` for test quality rules.

## Fresh Test Author (optional)
Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.
On `Review: standard` work, dispatch a Test Author subagent from the Behavior Contract alone, with no implementation code in its context.

## Done when
All Behavior Contract invariants pass real boundary tests, with zero tautological or mock-only tests.

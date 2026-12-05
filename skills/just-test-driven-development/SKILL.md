---
name: just-test-driven-development
description: Test-driven development on agreed public seams: Red-Green-Refactor one behavior at a time, focused on non-trivial invariants without tautological or mock-only tests.
---

# just-test-driven-development

Test through public seams (a function, CLI command, API route, or state boundary) rather than internal helpers or chains of mocks.

1. Agree on the seam before writing any test. Never dump a big batch of tests before understanding the code.
2. Write one failing test for one real behavior, run it, and confirm it fails for the right reason.
3. Write the smallest code that makes it pass. Never relax an assertion or threshold to get green.
4. Refactor duplication while keeping the suite green.

Write permanent tests where a silent regression hurts: branching logic, parsers, security boundaries, persistence, money or math invariants, concurrency, and cross-OS paths. Skip tests for static copy, constants, or trivial wiring better verified by running the app.

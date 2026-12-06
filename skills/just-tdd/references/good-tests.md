# Good tests

Checklist for `just-tdd`.

## Do
- Test behavior through the public boundary, not private helpers.
- Derive expected values from the Source of truth (spec, contract, RFC, reference output).
- Name tests by behavior: `rejects_expired_token`, not `test_1`.
- One reason to fail per test; keep inputs minimal and concrete.
- Cover boundaries: empty, one, max, invalid, and error paths.
- Use real collaborators; mock only external boundaries (network, clock, filesystem, third-party services).
- For a bug fix, write the regression test first and watch it fail on the old code.

## Avoid
- **Tautological tests:** expected values computed by the code under test or copied from its output.
- **Mock-only tests:** assertions that only check a mock was called.
- Asserting internal call order, private state, or implementation structure.
- Sleeps and wall-clock dependence; inject a clock instead.
- Shared mutable state between tests.

## Self-check
Mutate the production code (flip a condition). If no test fails, the tests are too weak.

---
name: just-debug
description: Use when diagnosing a bug, failing test, error, regression, or slowdown where the root cause is not yet proven.
---

# just-debug

Do not guess or patch symptoms. Build a fast failing check before reading code to form theories.

1. Run or write the smallest deterministic command that reproduces the failure, and shrink the input until every remaining piece is needed (for intermittent flakes, amplify with a 100x stress loop).
2. List 3 to 5 ranked hypotheses, each stating what would disprove it.
3. Add temporary log probes tagged `[DEBUG-<id>]` only where needed for the top hypothesis (redact tokens/secrets before logging), run the repro, and read the output at the failing seam.
4. Write a regression test at the public seam, apply the minimal fix, remove every `[DEBUG-<id>]` probe (check with `grep`), and re-run all project checks now.

If three fix attempts fail, stop patching and talk through the underlying design or assumption mismatch with the user.

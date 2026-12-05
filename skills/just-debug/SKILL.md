---
name: just-debug
description: Systematic 4-phase debugging: build a fast red repro, form 3-5 falsifiable hypotheses, isolate with temporary [DEBUG-xxxx] probes, verify fix, and break at 3 failed attempts.
---

# just-debug

Do not guess or patch symptoms. Build a fast failing check before reading code to form theories.

1. Run or write the smallest deterministic command that reproduces the failure, and shrink the input until every remaining piece is needed.
2. List 3 to 5 ranked hypotheses, each stating what would disprove it.
3. Add temporary log probes tagged `[DEBUG-<id>]` only where needed for the top hypothesis, run the repro, and read the output.
4. Write a regression test if the bug lives in testable logic, apply the minimal fix, remove every `[DEBUG-<id>]` probe (check with `grep`), and re-run all project checks now.

If three fix attempts fail, stop patching and talk through the underlying design or assumption mismatch with the user.

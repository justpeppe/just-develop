---
name: just-debug
description: "Use when diagnosing a bug, failing test, flaky CI failure, regression, or slowdown."
---

# just-debug

**Iron Law #2: prove the root cause before writing any fix.** A patch without a red-capable
reproduction is a guess, even when the suite turns green.

Read `references/root-cause-and-loops.md` for loop construction, minimization, instrumentation, and
the full 3-Fix Breaker contract.

## Step 1 — Hard gate: build a red-capable feedback loop

- Find one deterministic command that fails now and will pass only when the bug is fixed.
- Narrow it to the smallest command that still exercises the reported behavior: one test, one
  module, one request, one script.
- For flakes, loop the repro `100x` and record the failure count. A loop that never goes red is not
  red-capable; fix the loop before touching product code.
- Record the exact command, input, environment, and observed failure. If the bug cannot be
  reproduced, say so plainly and list what you need from the user instead of guessing.

## Step 2 — Minimize, then form falsifiable hypotheses

- Cut the repro input down while it still fails; remove one variable per run.
- Write 3–5 hypotheses, each with the observation that would confirm or kill it.
- Instrument only at seams with `[DEBUG-xxxx]` probes that print the actual value, branch taken, or
  timing. Never leave a probe in permanently.
- Read the failing code and its call sites before proposing a change.

## Step 3 — Delegate the regression test and the fix

- Call the Skill tool with "just-tdd" so the minimized repro becomes a failing regression test
  first, then the smallest fix that makes it pass.
- Keep the test on the public seam and free of mock-only proof; the repro, not the implementation,
  defines expected behavior.
- Do not refactor inside the RED -> GREEN step. Refactor only after GREEN.

## Step 4 — Remove probes and re-verify

- Grep the whole repository for `[DEBUG-xxxx]` and delete every probe you added.
- Re-run the repro, the regression test, and the surrounding suite from a clean state.
- Confirm the original failure mode is gone and no new failure appeared anywhere else.

## Step 5 — 3-Fix Breaker

- After 3 failed fix attempts, stop implementing and re-examine the design and the hypothesis set
  with the user.
- Report what each attempt ruled out. Never keep trying variations of the same guess.

## Done when

- Root cause is proved by a red-capable loop and a passing regression test.
- Grep shows zero leftover `[DEBUG-xxxx]` probes.
- The branch suite passes with the exact verify command recorded.

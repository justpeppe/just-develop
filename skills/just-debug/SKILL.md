---
name: just-debug
description: "Use when something is broken or stopped working: error, crash, wrong output, failing or flaky test, regression, slowdown."
---

# just-debug

**Rule:** prove the root cause with a failing reproduction before writing any fix. A patch without a
verified failure is a guess, even when tests pass.

Read `references/root-cause-and-loops.md` for Repro Gate checks, minimization, temporary logging,
and the 3-attempt stop contract.

## Delegation and chat

By default, give reproduction and triage to one fresh-context worker (exact command, input,
environment, file paths): running a failing test suite, a noisy build, or checking more than one
hypothesis. Run inline only one trivial command with short output. The worker returns the
named-field digest in `just-develop` `references/delegation.md`, plus the minimized input; its
`Failure:` field holds the failing assertion or error line, never the whole log. Choosing the
hypothesis stays here. Without subagents, do it inline and add `Delegation: inline (<reason>)`.

Tell the user plainly what broke, why, and what was changed; keep traces and loop output out of chat.

## Step 1 — Repro Gate: build a deterministic failing command

- Find one deterministic command that fails now and will pass only when the bug is fixed.
- Narrow it to the smallest command that still exercises the reported behavior: one test, one
  module, one request, one script.
- For flakes, run the repro in a `100x` counted loop and record the failure rate. A loop that
  never fails is not a repro; fix the repro before touching product code.
- Record the exact command, input, environment, and observed failure. If the bug cannot be
  reproduced, say so plainly and list what you need from the user instead of guessing.

## Step 2 — Minimize and test hypotheses

- Cut the repro input down while it still fails; remove one variable per run.
- Write 3–5 hypotheses, each with the observation that would confirm or refute it.
- Read the failing code and its call sites before proposing a change.
- Verify non-trivial math, timestamp/latency deltas, byte counts, or regex hypotheses with a short read-only script in the target runtime instead of mental execution; if blocked, report `Not checked: not computed — <reason>`.
- If needed, add temporary diagnostic logging only at module boundaries to inspect values, branches,
  or timings; mark each with one unique string, track every touched file and symbol, and never log
  secrets or full records.

## Step 3 — Regression test and minimal fix

- If no focused failing regression test covers the bug yet, `Call the Skill tool with "just-tdd"`
  so the minimized repro becomes a failing regression test first, then write the smallest fix
  that makes it pass.
- If a focused failing regression test already covers the bug on the public boundary, confirm it
  fails for the expected reason and write the smallest fix that makes it pass.
- Keep the test on the public boundary and free of mock-only proof; the repro, not the
  implementation, defines expected behavior.
- Do not refactor while moving from fail to pass. Clean up structure only after tests pass.

## Step 4 — Remove temporary logs and re-verify

- Inspect `git diff` across every touched file and remove every temporary diagnostic log you added.
  Outside git, walk the tracked file and symbol list and search for the marker string.
- Re-run the repro command, the regression test, and the surrounding suite from a clean state.
- Confirm the original failure mode is gone and no new failure appeared anywhere else.

## Step 5 — Stop after 3 failed attempts

- After 3 failed fix attempts, stop editing code and re-examine the design and assumptions with the
  user.
- Report what each attempt ruled out. Never keep trying variations of the same guess.

## Done when

- Root cause is proved by a deterministic failing repro and a passing regression test.
- `git diff` (outside git, a marker search) confirms zero temporary diagnostic logs remain.
- The branch suite passes with the exact verify command recorded.
- If `just-develop` called this skill, return to it instead of calling it again.

# Glossary

Canonical terms used across just-develop skills.

- **Auto / Manual:** `Auto` skills are model-invoked via `Call the Skill tool with "<name>"`. `Manual` skills are user-invoked only via `/<name>` (`disable-model-invocation: true`, `policy.allow_implicit_invocation: false`).
- **Auto-clarity:** drop terse shorthand and write full plain prose in the user's language on risk, irreversible effects, or confusion.
- **Track 1-4:** `just-develop` routes. 1 Spike (throwaway), 2 Direct (at most 2 slices, chat plan), 3 Guided Plan (`.just/<slug>/plan.md`), 4 Critical / One-Way (`Reversible: no`).
- **`Review: quick | standard`:** per-task verification tier. `quick` = suite plus self-check; `standard` = fresh `just-code-review`, required for data, migrations, security, external I/O, or test changes.
- **`Reversible: yes | no`:** per-task flag. `no` triggers Expand->Migrate->Contract and adversarial `CLAIM->DOUBT->RECONCILE` review.
- **Expand->Migrate->Contract:** add a backward-compatible new path, migrate callers and data, then remove the old path.
- **Iron Law:** non-negotiable rule. #1 test-first (`just-tdd`); #2 root-cause-first (`just-debug`).
- **Prior-Art Matrix:** table of repo patterns, official standards, and mature packages built by `just-aim-higher`.
- **Test Spec:** pre-code contract stating Seam, `input -> output` cases, and Test Oracle.
- **Test Oracle:** independent source of truth (requirement, contract, RFC, reference output) fixed before reading implementation.
- **Seam / Seam Rule:** public boundary where behavior is tested without mocking internals; extract one when 2+ real callers exist.
- **Deletion Test:** what breaks if this helper or abstraction is deleted or inlined?
- **Safety Floor:** timeouts on network and subprocess calls, bounded reads, `with` context managers, atomic temp-write then replace.
- **`shortcut: <limit>, <upgrade trigger>`:** inline comment marking intentional simplicity debt, its ceiling, and when to replace it.
- **Red-Capable Loop:** deterministic reproduction that reliably fails on the bug (100 runs for flakes) before hypothesizing fixes.
- **3-Fix Breaker:** after 3 failed fix attempts, stop and re-examine the design with the user.
- **`CLAIM->DOUBT->RECONCILE`:** adversarial review posture testing whether a `Reversible: no` change survives worst-case inputs and failures.
- **Verdict / Not checked:** mandatory completion footer (`Approve | Revise N first`, `Ship | Fix N first`, `Top N fixes | Nothing critical`) plus explicit unverified gaps.
- **Fast / Execution / Strong role:** subagent tiers (fast read-only lookup, isolated coding slice, strong fresh review). Declare a sequential fallback when a host lacks tiers.
- **Elephant / Goldfish:** the context-rich planner drafts the plan with zero code (Elephant); a fresh subagent without chat history audits it cold (Goldfish).
- **No-op:** a rule that repeats default model behavior and adds tokens with no behavioral change.
- **Sediment:** stale rules left in place because adding feels safe and removing feels risky.
- **Environment Cache:** agent doc duplicating facts discoverable in one file or command that go stale.
- **Weak Context Pointer:** vague always-loaded reference that fails to trigger the right out-of-context file.

# Glossary

Canonical terms used across just-develop skills.

- **Auto / Manual:** `Auto` skills are model-invoked via `Call the Skill tool with "<name>"`. `Manual` skills are user-invoked only via `/<name>` (`disable-model-invocation: true`, `policy.allow_implicit_invocation: false`).
- **Auto-clarity:** internal rigor never changes; chat is calibrated to the user's language and level. On risk, irreversible effects, or confusion, drop terse shorthand and write full plain prose.
- **Zero-behavior edit:** a change no user or test can observe in behavior: typos, wording, comments, formatting. The only edits made without a skill.
- **Slice:** one independently verifiable change with its own file set and `Verify:` command.
- **Track 1-4:** `just-develop` routes. 1 Prototype (delegated to `just-prototype` in `.just/prototype/<slug>/` or explicit-yes `prototype/<slug>` branch), 2 Direct (at most 2 slices, chat plan), 3 Guided Plan (`.just/plans/<slug>/plan.md`; older plans: `.just/<slug>/`), 4 Critical / One-Way (`Reversible: no`).
- **`Review: quick | standard`:** per-task verification tier. `quick` = suite plus the coordinator's Verify rerun and one spot-checked claim; `standard` = fresh `just-code-review`, required for data/migrations, security, shared state, external I/O, or changes that weaken or delete existing tests. This is the canonical trigger list.
- **`Reversible: yes | no`:** per-task flag. `no` triggers Expand->Migrate->Contract and a `Worst-Case Check` review.
- **Expand->Migrate->Contract:** add a backward-compatible new path, migrate callers and data, then remove the old path.
- **Prior-Art Matrix:** table of repo patterns, official standards, and mature packages built by `just-aim-higher`.
- **Behavior Contract:** pre-code contract stating Boundary, `input -> output` Cases, and Source of truth.
- **Source of truth:** independent specification (requirement, contract, RFC, reference output) fixed before reading implementation.
- **Boundary:** public module interface where behavior is tested without mocking internals; extract a separate module only when 2+ real callers exist.
- **Deletion Test:** what breaks if this helper or abstraction is deleted or inlined?
- **Safety Floor:** timeouts on network and subprocess calls, bounded reads, `with` context managers, atomic temp-write then replace.
- **Repro Gate:** deterministic reproduction command that fails reliably on the bug (`100x` run for flakes) before hypothesizing fixes.
- **Stop after 3 failed attempts:** after 3 missed fixes, stop editing code and re-examine the design and assumptions with the user.
- **Worst-Case Check:** adversarial review check for `Reversible: no` or security-sensitive changes: restate the promise, attack with failure and abuse cases, and prove safety or block the change.
- **Verdict / Not checked:** mandatory completion footer (`Approve | Revise N first`, `Ship | Fix N first`, `Top N fixes | Nothing critical`, `N environment improvements routed | No action needed`) plus explicit unverified gaps.
- **Fast / Execution / Strong role:** subagent tiers. Fast = read-only lookup or digest; Execution = one task with a verify command, debug triage; Strong = `Reversible: no`, security, data migrations, debugging after 2 failed hypotheses, reviewing Execution work. Declare a sequential fallback when a host lacks tiers.
- **Verifier:** the cold reviewer (or the coordinator's Verify rerun for `Review: quick`) that checks a task; prefers a different model than the author, else `Not checked: same-model verifier`.
- **Cold Plan Review (Goldfish gate):** the Plan Author drafts the plan with zero code; a fresh Cold Reviewer without chat history audits it cold.
- **`Delegation: inline (<reason>)`:** footer printed when work meant for a subagent ran in the main chat. Never claim a worker or isolation that did not exist.
- **Code pointer:** `file` plus symbol or heading; add a line when that is not enough (diffs, diagnostics, logs, config). Verify it exists before citing it.
- **Redundant:** a rule that repeats default model behavior and adds tokens with no behavioral change.
- **Stale:** an outdated rule kept around because adding feels safe and removing feels risky, or a factual claim the repository contradicts.
- **Duplicated:** an agent doc repeating facts already discoverable in one file or command that drift out of sync.
- **Vague:** an always-loaded pointer too imprecise to trigger the right on-demand file.

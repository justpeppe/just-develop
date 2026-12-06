---
name: just-code-review
description: "Use when reviewing a diff, auditing codebase health, or listing shortcut debt; session audits use /just-rewind."
---

# just-code-review

Pick one mode before reading code and say which mode you are in. Do not mix a diff verdict with a
whole-repository audit verdict.

Read `references/code-review.md` for the rubric, severity levels, finding template, adversarial
review contract, and `shortcut:` ledger format.

## Subagents

Start every subagent with a fresh context window; pass only an isolated task block and exact file
paths.

## Mode 1 — Diff Review (`BASE..HEAD`)

Use when the user asks to review a branch, pull request diff, or uncommitted change.

1. Establish the diff with `git diff --stat BASE..HEAD` and `git diff BASE..HEAD`. If no base is
   given, use the merge base against the default branch and state it.
2. Spawn 2 parallel fresh Goldfish reviewers:
   - **Reviewer A — Standards & Callers:** modified files plus their call sites, real load, trust
     boundaries, error paths, and Fowler-style smells. It cites `just-code-design` by name rather
     than restating its rules.
   - **Reviewer B — Spec & Anti-Tautology:** diff against `.just/<slug>/plan.md` or the user request,
     scope creep, tautological or mock-only tests, and adversarial `CLAIM->DOUBT->RECONCILE` for
     every change marked `Reversible: no`.
   - On Codex set `fork_turns: "none"` so neither reviewer inherits chat history.
3. Verify every finding on the real code before accepting it. Drop anything you cannot point at with
   `file:line`.
4. Report each finding in 4 plain-English lines: **What** / **Problem** / **Fix** / **If skipped**.
   Group them under `Must fix`, `Should fix`, and `Nice to have`.
5. Approve only when no `Must fix` finding remains. Do not rewrite the branch yourself unless the
   user asks; review first.

## Mode 2 — Repo Audit & `shortcut:` Debt Ledger

Use when the user asks for codebase health, risk areas, cleanup candidates, or debt.

1. Rank findings in this order: bugs, security and trust boundaries, untested risky paths, slow
   paths, then deletion candidates. Each item gets `path:line`, impact, and a concrete fix.
2. Grep for `shortcut:` comments and build the ledger with columns: location, limit, upgrade
   trigger, status (`ok`, `no-trigger`, `expired`). An entry with no trigger is a review finding.
3. Flag high-churn modules that import raw packages directly and carry no `shortcut:` note as
   review candidates; they are where future breakage concentrates.
4. Keep the report to the top findings the user can act on now, not an inventory of everything.

## Boundaries

- Session friction, token waste, and agent docs or rules are not code review. Tell the user to run
  `/just-rewind` for a session audit.
- Hook, linter, MCP, and automation configuration is not code review. Tell the user to run
  `/just-setup` for repository automation advice.
- Plan-gate review with the Elephant/Goldfish contract belongs to `just-develop`; do not duplicate
  its review rules here.

## Done when

- Mode 1 prints `Verdict: Ship | Fix <N> first` plus `Not checked: <areas>`.
- Mode 2 prints `Verdict: Top <N> fixes | Nothing critical` plus `Not checked: <areas>`.
- Every accepted finding is verified against real code and tagged with `path:line`.

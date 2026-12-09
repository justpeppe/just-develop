---
name: just-code-review
description: "Use when asked whether code or a diff is clean, safe or ready, to review or audit it, or list TODO debt; session audits use /just-rewind."
---

# just-code-review

Pick one mode before reading code. Do not mix a diff verdict with a whole-repository audit verdict.

| Request | Mode |
| --- | --- |
| Names a diff, branch, commit, PR, or "my changes" | 1 |
| Asks about codebase health, risks, cleanup, or TODO debt | 2 |
| Neither named, uncommitted or unmerged changes exist | 1 |
| Neither named, nothing changed | 2 |

## Output

Lead with a plain colleague summary: is it safe to use, and what matters most. Then the findings.
`Verdict:` and `Not checked:` stay literal and come last. When another skill called this one,
return the findings and footer to it without narrating them in chat.

Read `references/code-review.md` for the checklist, severity levels, finding format, Worst-Case
Check, and `TODO / FIXME / HACK` ledger rules.

## Subagents

Start every subagent with a fresh context window; pass only an isolated task block and exact file paths.

## Mode 1 — Diff Review (`BASE..HEAD` or Uncommitted)

Use when the user asks to review committed branch changes or uncommitted working-tree changes.

1. Establish the exact diff (outside git, compare the plan folder's `baseline/` copies with the current
   files and include the new-file list; with no baseline, say so under `Not checked`):
   - For branch diffs, run `git diff --stat BASE..HEAD` and `git diff BASE..HEAD` (use the merge
     base against the default branch if no base is given and state it).
   - For uncommitted work, run `git diff HEAD` plus `git status --porcelain` so staged, unstaged,
     and untracked files are all included.
2. Spawn cold reviewers (`fork_turns: "none"` on Codex). Use 1 reviewer covering both passes only
   when the diff stays inside one module or area and hits no risk trigger. Use 2 in parallel when
   it crosses a module boundary or hits any risk trigger: `Reversible: no`, security, data or
   migrations, shared state, external I/O, or weakened or deleted tests. Without subagents, run the
   passes here and add `Delegation: inline (<reason>)`.
   Run reviewers one tier above the diff's author (or another model family) so the model is
   different from the one that wrote the diff; otherwise add `Not checked: same-model verifier`.
   - **Pass 1 — Code, Callers & Safety:** modified files plus call sites, real load, trust
     boundaries, error paths, and structural smells; cites `just-code-design` rather than
     restating its rules.
   - **Pass 2 — Scope, Contract & Test Proof:** diff against the plan folder's `plan.md` (`.just/plans/<slug>/`) or the user
     request, scope creep, tautological or mock-only tests, and **Worst-Case Check** (promise ->
     failure/abuse case -> proof or blocker) for every `Reversible: no` or security-sensitive
     change.
3. Verify every finding against the real code before accepting it. Drop anything you cannot point
   at with a verified code pointer (file plus symbol, heading, or line).
4. Report each finding in 3 plain-English parts under `Must fix`, `Should fix`, or `Nice to have`:
   - `Location:` `<file, symbol or line> — <changed behavior>`
   - `Risk:` `<concrete impact if left unfixed>`
   - `Change:` `<smallest concrete fix>`
5. Do not rewrite the branch yourself unless the user asks; finish the review first.

## Mode 2 — Repo Audit & `TODO / FIXME / HACK` Debt Ledger

Use when the user asks for codebase health, risk areas, cleanup candidates, or tracked debt.

1. Rank findings in priority order: bugs, security and trust boundaries, untested risky paths,
   slow paths, then deletion candidates. Each item gets a code pointer, risk, and a concrete fix.
   Name the single first cleanup to do as `Chore #1`.
2. Grep for `TODO`, `FIXME`, and `HACK` comments across the repository and build the debt ledger
   with columns: `Location | Note | Revisit condition | Status` (`ok`, `no-trigger`,
   `triggered`). Any entry missing a revisit condition or whose trigger is already met is a
   review finding.
3. Flag high-churn modules that make raw external dependency calls with no revisit note as review
   candidates.
4. Keep the report focused on the highest-value fixes the user can act on now.

## Boundaries

- Session friction, token waste, and agent docs or rules are not code review. Tell the user to run
  `/just-rewind` for a session audit.
- Hook, linter, MCP, and automation configuration is not code review. Tell the user to run
  `/just-setup` for repository automation advice.
- Plan-gate review with the Cold Plan Review (Goldfish gate) contract belongs to `just-develop`;
  do not duplicate its review rules here.

## Done when

- Mode 1 prints `Verdict: Ship` only when zero `Must fix` findings remain, or `Verdict: Fix <N> first` (where `<N>` is the `Must fix` count), plus `Not checked: <areas>`.
- Mode 2 prints `Verdict: Top <N> fixes | Nothing critical` plus `Not checked: <areas>`.
- Every accepted finding is verified against real code and carries a code pointer.

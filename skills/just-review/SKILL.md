---
name: just-review
description: Fresh-context reviewer unifying 2-axis diff review (Standards + Spec + connected callers), whole-repo audit, and shortcut debt ledger in plain-language 4-part findings.
---

# just-review

Pick the mode from the user's request (ask once if unclear): diff review, whole-repo audit, or debt ledger.

## Diff review

Run fresh-context reviewers on a strong/reasoning model without telling them what to ignore:
1. Standards and connected code: read modified files and their callers (`BASE..HEAD`), checking real load behavior, trust boundaries, missing tests on risky logic, bloat (`just-code-design`), redundant or workaround-hiding comments, and classic smells (duplication, long functions, feature envy).
2. Spec check: compare the diff against `.just/<slug>/plan.md` (and `.just/<slug>/tasks/` if present) or the user's request for missing items, scope creep, and weakened checks.

## Repo audit and debt ledger

- Repo audit: scan for bugs, security holes, untested risky paths, slow paths, and deletion or merge candidates.
- Debt ledger: grep for `shortcut:` comments and list each limit, upgrade trigger, and any entry missing a trigger (`no-trigger`).

## Output format

Group findings under `Must fix`, `Should fix`, and `Nice to have`. Number each finding with four lines:
- What this is (file or symbol and short summary)
- Problem (exact input or scenario that breaks)
- Fix (smallest concrete change)
- If we skip it (real impact in plain words)

End with `Verdict: Ship` or `Verdict: Fix <N> first`, and `Not checked: <areas>`.

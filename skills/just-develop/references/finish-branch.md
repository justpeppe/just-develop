# Finish branch (local only)

Closing gate for `just-develop`. No PR steps.

## Step 1 — Fresh verification
Run the full test and lint suite in this turn. Read the exact exit code and output.
- **Green baseline:** exit `0` is required; on failure, stop and fix.
- **Already failing before the change:** require zero new failures compared with the recorded earlier run, report the old ones, and never call a red suite green. With no record, rerun the old code safely or say the origin is unknown.
- **No suite:** run each task's `Verify`, state that there are no automated tests, and give the user 1-3 manual checks to try.

## Step 2 — Review the actual diff
Classify what really changed (baseline copies outside git), whatever the track said, Track 2 included:
- No trigger: suite plus self-check.
- Any `standard` trigger from `glossary.md`: `Call the Skill tool with "just-code-review"`. Skip if this exact diff was already reviewed.
- `Reversible: no`: the same, with a `Worst-Case Check`.

Record `Review: quick`, or `Review: standard because <trigger>`. Also fix any repo doc claim this change made false.

## Step 3 — One closing message
Send ONE message: what now works, how it was verified, anything not checked, and a question asking whether it behaves as expected, plus only the matching situation below and, when any exist, the archive choice from Step 4. For non-developers say "saved" and "copy" in plain words; give developers the technical detail, including a `HEAD status:` line.

Detect read-only with `git rev-parse --is-inside-work-tree`, `git rev-parse --verify -q HEAD`, `git rev-parse --git-dir`, `git rev-parse --git-common-dir`, and `git symbolic-ref --quiet HEAD`. Differing `--git-dir` and `--git-common-dir` means a linked worktree.

| Situation | Say / offer |
| --- | --- |
| Not git (`non-git.md`) | Files are saved; earlier versions are in the plan folder's `baseline/`. Offer `git init` only if never declined |
| This task's changes not committed | Offer to commit only the task's files, before any merge option |
| Unborn `HEAD` | Files are saved but not committed; offer a first commit of the task's files |
| Already on the base branch | Saved; no merge question |
| Feature branch | `git switch <base> && git merge --no-ff <branch>`, or stay on `<branch>` |
| Detached `HEAD` | `git switch -c <new-branch>` to keep the commits, or leave as is |

Wait for the user. Merge, `git init`, and every other consent-listed action run only on an explicit yes to that action; a bare "it works" is not that yes. Never offer `git merge` for a `prototype/<slug>` branch (prototypes stay local and close inside `just-prototype` with Keep / Discard / Promote).

## Step 4 — Archive `.just/`
In the Step 3 message, list only the items that exist and ask which to archive: the plan folder (`.just/plans/<slug>/`, or an older `.just/<slug>/`), `.just/prototype/<slug>/`, and `.just/research/` reports the plan cites. Once the user confirms it works, archive only what the user picks, each under its own name in `.just/archive/<YYYY-MM-DD>-<slug>/` (`plan/`, `prototype/`, `research/`); silence or "none" moves nothing, so research and decisions stay reusable. Never offer `.just/decisions/`. In git, first ensure the `info/exclude` entry. Never commit `.just/`.

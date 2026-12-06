# Finish branch (local only)

Closing gate for `just-develop`. No PR steps.

## Step 1: Fresh verification
Run the full test and lint suite in this turn. Read the exact exit code and output. Exit `0` is required; on failure, stop and fix.

## Step 2: Archive `.just/`
If `.just/<slug>/` exists, ask the user whether everything works as expected. On confirmation, ensure `.just/` appears once in the file printed by `git rev-parse --git-path info/exclude`, then move `.just/<slug>/` to `.just/archive/<YYYY-MM-DD>-<slug>/`. Never commit `.just/`.

## Step 3: Detect HEAD and offer local options
Run read-only `git rev-parse --git-dir`, `git rev-parse --git-common-dir`, and
`git symbolic-ref --quiet HEAD`. Compare `--git-dir` and `--git-common-dir` to detect whether you
are inside a linked worktree, then print `HEAD status: attached (<branch>)` or
`HEAD status: detached` (adding `, linked worktree` when the two paths differ), followed by only
the matching copy-paste commands.

- **Attached:**
  1. `git switch <base> && git merge --no-ff <branch>`
  2. Stay on `<branch>`.
- **Detached:**
  1. `git switch -c <new-branch>` to keep commits on a named branch.
  2. Leave the workspace as-is.

Wait for the user. Run branch-mutating git only if the user explicitly says so.

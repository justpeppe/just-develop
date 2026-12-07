# Parallel worktrees

Sequential execution is the default. Use this only when slices are provably independent.

## Step 0 — Where am I?
Run `git rev-parse --git-dir` and `git rev-parse --git-common-dir`, and check for submodules. If the
two paths differ, you are already inside a linked worktree: do not create a nested one; run
sequentially or use the host's native worktree tool from the main checkout. Never nest a worktree
inside an existing worktree or submodule.

## Step 1 — Native tool first, cap 4
Use the host's native worktree isolation (for example Claude `EnterWorktree`); never fight the harness. Without native isolation, run sequentially; do not ask to set one up. At most 4 concurrent worktrees.

## Step 2 — Binary preflight
- `git status --porcelain` must be empty.
- File sets across slices must be disjoint. Any overlap means run sequentially.
- Shared build output, IDE instance, ports, and databases are serial resources: slices that need one run one at a time.
- Inspect untracked local config (`.env`, `.venv`, `.envrc`). If a slice needs it, warn the user and run serially. Never guess or copy secrets.

## Step 3 — Execute, integrate, clean up
1. Each slice worker commits all its changes inside its worktree.
2. Integrate sequentially into the target branch with `git merge --no-ff <branch>` or `git cherry-pick <sha1> <sha2>`.
   - Empty cherry-pick: `git cherry-pick --skip`.
   - One-file conflict: edit, `git add`, `git cherry-pick --continue`.
   - Multi-file conflict: `git cherry-pick --abort` and escalate to the user.
3. Pre-cleanup gate: run `git -C <wt> status --porcelain`. Discard untracked test artifacts only if safe and expected; otherwise stop and ask before any forced removal.
4. Remove with `git worktree remove <wt>` (no `--force`), then `git worktree prune`.

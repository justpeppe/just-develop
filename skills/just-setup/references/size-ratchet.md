# File-size ratchet (opt-in, local, this clone only)

Used by `just-setup` Action 3. A git `pre-commit` check; it is a reminder with teeth, not a security gate: `git commit --no-verify` skips it, and teammates do not get it.

## Rule

| Staged file | Result |
| --- | --- |
| New file over 20,000 B | fail |
| Existing file crossing 20,000 B | fail |
| Already over, grows at most 1,000 B in this commit | pass |
| Already over, grows more | fail |
| Copy of an oversized file | fail, like a new file |
| Pure rename, shrink, lockfile, binary, minified or generated asset | pass |

The allowance is per commit, so slow growth across many commits is possible. During a merge, other people's growth counts too. An agent needs the user's approval before using `--no-verify`.

## Script: `file-size-ratchet.py`

Python 3 standard library only. Write it verbatim. `--base <ref>` compares `<ref>...HEAD` for CI (needs full history); there the 1,000 B allowance covers the whole range.

```python
"""File-size ratchet: new files <= 20,000 B; oversized legacy files grow <= 1,000 B."""

import subprocess
import sys

CAP, GROWTH = 20_000, 1_000
SKIP_NAMES = ("go.sum", "package-lock.json", "pnpm-lock.yaml")
SKIP_SUFFIXES = (".lock", ".min.js", ".min.css", ".map", ".svg")


def git(*args):
    run = subprocess.run(["git", *args], capture_output=True, timeout=30, check=False)
    return run.stdout if run.returncode == 0 else None


def size(spec):
    out = git("cat-file", "-s", spec)
    return None if out is None else int(out)


def changed(diff_args):
    """Return (old_path, new_path) pairs, or None when git cannot produce the diff.

    old_path is None for a copy: it is a new file and inherits no legacy allowance.
    """
    options = ["--name-status", "-z", "-M", "--no-relative", "--diff-filter=AMRCT"]
    raw = git("diff", *options, *diff_args, "--")
    if raw is None:
        return None
    fields = iter(raw.decode("utf-8", "surrogateescape").split("\0")[:-1])
    pairs = []
    for status in fields:
        old = new = next(fields)
        if status[0] in "RC":  # renames and copies emit two paths
            new = next(fields)
        pairs.append((None if status[0] == "C" else old, new))
    return pairs


def violation(spec, new, old_spec):
    now = size(spec)
    name = new.rsplit("/", 1)[-1].lower()
    if now is None or now <= CAP or name in SKIP_NAMES or name.endswith(SKIP_SUFFIXES):
        return None
    blob = git("cat-file", "blob", spec)
    if blob is None or b"\0" in blob[:8192]:
        return None
    before = None if old_spec is None else size(old_spec)
    limit = CAP if before is None or before <= CAP else before + GROWTH
    return f"{new}: {now} B > {limit} B; split by responsibility" if now > limit else None


def main(argv):
    old_rev, diff_args, prefix = "HEAD", ["--cached"], ":"
    if argv:
        if len(argv) != 2 or argv[0] != "--base":
            print("usage: file-size-ratchet.py [--base <ref>]", file=sys.stderr)
            return 2
        merge_base = git("merge-base", argv[1], "HEAD")
        if merge_base is None:
            print("file-size ratchet: no merge base with that ref", file=sys.stderr)
            return 2
        old_rev = merge_base.decode().strip()
        diff_args, prefix = [old_rev, "HEAD"], "HEAD:"
    pairs = changed(diff_args)
    if pairs is None:
        print("file-size ratchet: cannot read the git diff", file=sys.stderr)
        return 2
    failed = 0
    for old, new in pairs:
        old_spec = None if old is None else f"{old_rev}:{old}"
        message = violation(prefix + new, new, old_spec)
        if message:
            print(message, file=sys.stderr)
            failed = 1
    return failed


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## Install

1. Not a git repository: say so in one line and skip. Never run `git init` for this.
2. Stop and only print the steps when `git config --get core.hooksPath` returns a value, when a hook manager is configured (Husky, lefthook, the `pre-commit` framework), or when the existing hook is not a shell script. A hooks path can be shared by other repositories or tracked by the team.
3. Always write the script to `$(git rev-parse --git-common-dir)/file-size-ratchet.py`. This is the one destination in main checkouts and linked worktrees alike: all worktrees share the hook, and the shim reads from there.
4. Find the hook with `git rev-parse --git-path hooks/pre-commit`.
   - Absent: create it with `#!/bin/sh` followed by the shim.
   - Present: never overwrite it. Insert the shim right after its first line, so an `exit` or `exec` further down cannot skip it. Keep a newline before and after the inserted block, adding one when the first line has none, so no line gets glued to a marker.
   - Shim markers already present: replace only that block.
5. Make the hook executable (`chmod +x`) and keep it LF-only.
6. Run the script once and report the result. Tell the user how to remove it: delete the marked block and the script.

## Shim

```sh
# file-size-ratchet:start
ratchet="$(git rev-parse --git-common-dir)/file-size-ratchet.py"
ratchet_py=
for py in "py -3" python3 python; do
  if $py -c 'import sys; sys.exit(sys.version_info < (3, 7))' >/dev/null 2>&1; then
    ratchet_py=$py
    break
  fi
done
if [ -n "$ratchet_py" ] && [ -f "$ratchet" ]; then
  $ratchet_py -X utf8 -I "$ratchet" || exit 1
else
  echo "warning: file-size ratchet skipped (no Python 3 or script missing)" >&2
fi
# file-size-ratchet:end
```

Failure modes differ; say so when installing:
- **Fails open:** with no working Python 3, or no script, the commit proceeds with a warning (`exit 0`).
- **Fails closed:** when the script runs but cannot read the git diff it exits `2` and the commit is refused. A single unreadable entry, such as a submodule link, is skipped.

 On Windows, Git runs this hook with its bundled shell; confirm it with one test commit.

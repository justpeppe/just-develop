"""Dangerous git command and shell wrapper detection policy."""

from dataclasses import dataclass
import re

from guardrail_lib.shell_tokens import (
    SimpleCommand,
    cmd_base,
    strip_quotes,
    tokenize_commands,
)

MAX_WRAPPER_DEPTH = 4

REASON_GIT = (
    "BLOCKED: destructive or branch-mutating git command "
    "('push', 'merge', 'reset --hard', 'clean -f', 'branch' mutation, "
    "'checkout', 'switch', 'restore', 'stash drop/pop/clear', "
    "'commit --no-verify' or 'commit -n', hook or alias config overrides, "
    "'rebase', 'update-ref', 'filter-branch', tag delete/force, 'SKIP=' env). "
    "The user runs branch, merge, and push commands manually. "
    "This guard is best-effort, not a security boundary."
)

GIT_BLOCKED_SUBS = frozenset(
    {"push", "merge", "checkout", "switch", "rebase", "update-ref", "filter-branch"}
)
GIT_VALUE_OPTS = frozenset(
    {
        "-c",
        "-C",
        "--git-dir",
        "--work-tree",
        "--namespace",
        "--super-prefix",
        "--exec-path",
        "--config-env",
    }
)
GIT_ATTACHED_SHORT = frozenset({"c", "C"})
RISKY_CONFIG_KEY = re.compile(
    r"^(core\.hookspath|core\.fsmonitor|alias\..+|include\..+|includeif\..+)$",
    re.IGNORECASE,
)
CONFIG_READ_FLAGS = frozenset(
    {
        "--get",
        "--get-all",
        "--get-regexp",
        "--get-urlmatch",
        "--list",
        "-l",
        "--show-origin",
        "--show-scope",
    }
)
CONFIG_WRITE_FLAGS = frozenset(
    {
        "--unset",
        "--unset-all",
        "--add",
        "--replace-all",
        "--rename-section",
        "--remove-section",
    }
)

RISKY_ENV_NAMES = frozenset(
    {
        "SKIP",
        "PRE_COMMIT_ALLOW_NO_CONFIG",
        "GIT_CONFIG_COUNT",
        "GIT_CONFIG_PARAMETERS",
        "GIT_CONFIG_GLOBAL",
        "GIT_CONFIG_SYSTEM",
    }
)
RISKY_ENV_PS = re.compile(
    r"\$env:(SKIP|PRE_COMMIT_ALLOW_NO_CONFIG|GIT_CONFIG_\w+)\s*=",
    re.IGNORECASE,
)
ASSIGNMENT_RE = re.compile(r"^([A-Za-z_]\w*)=(.*)$")

COMMIT_VALUE_LONG = frozenset(
    {
        "--message",
        "--file",
        "--reuse-message",
        "--reedit-message",
        "--fixup",
        "--squash",
        "--author",
        "--date",
        "--template",
        "--cleanup",
        "--untracked-files",
        "--pathspec-from-file",
        "--trailer",
    }
)
COMMIT_VALUE_SHORT = frozenset("mFCct")
COMMIT_ATTACHED_SHORT = frozenset("uS")

BRANCH_MUTATING_FLAGS = frozenset(
    {
        "-d",
        "-D",
        "-f",
        "-m",
        "-M",
        "-c",
        "-C",
        "-u",
        "--delete",
        "--force",
        "--move",
        "--copy",
        "--set-upstream-to",
        "--unset-upstream",
        "--edit-description",
    }
)
BRANCH_VALUE_FLAGS = frozenset(
    {
        "--contains",
        "--no-contains",
        "--merged",
        "--no-merged",
        "--points-at",
        "--sort",
        "--format",
        "--abbrev",
        "--color",
        "--column",
    }
)

LAUNCHERS = frozenset({"env", "sudo", "command", "exec", "nohup", "time"})
LAUNCHER_VALUE_FLAGS = {
    "sudo": frozenset({"-u", "-g", "-C", "-h", "-p", "-r", "-t", "-U"}),
    "env": frozenset({"-u", "-C", "--unset", "--chdir"}),
    "exec": frozenset({"-a"}),
}
POSIX_SHELLS = frozenset({"sh", "bash", "zsh", "dash"})
SHELLS = POSIX_SHELLS | frozenset({"pwsh", "powershell", "cmd"})
SHELL_FLAG_RE = re.compile(
    r"^(--?command=?|(?:\/[a-z]+)*\/[ck])(?=$|[\"' \t])(.*)$",
    re.IGNORECASE | re.DOTALL,
)
POSIX_ATTACHED_FLAG_RE = re.compile(r"^(-[a-z]*c)([\"'].*)$", re.DOTALL)
POSIX_RUN_FLAG_RE = re.compile(r"^-[a-z]*c[a-z]*$")

INLINE_RUNNERS = re.compile(r"^(python[\d.]*|py|node|deno|bun)(\.exe)?$", re.IGNORECASE)
INLINE_FLAGS = frozenset({"-c", "-e", "-p", "--eval", "--print"})
INLINE_EXEC_HINT = re.compile(
    r"\b(subprocess|os\.system|os\.popen|child_process|execSync|spawn|Popen|exec)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class GitInvocation:
    global_opts: tuple[str, ...]
    subcommand: str
    sub_args: tuple[str, ...]


def parse_git_invocation(
    args: tuple[str, ...],
) -> tuple[GitInvocation, str | None]:
    """Parse git global options and subcommand once."""
    i, n = 0, len(args)
    global_opts: list[str] = []
    risky_hit: str | None = None
    while i < n:
        a = args[i]
        if a == "--":
            i += 1
            break
        if a in GIT_VALUE_OPTS:
            val = args[i + 1] if i + 1 < n else ""
            key = val.split("=", 1)[0].strip()
            if a in ("-c", "--config-env") and RISKY_CONFIG_KEY.match(key):
                risky_hit = f"git {a} hook/alias config"
            global_opts.extend((a, val) if i + 1 < n else (a,))
            i += 2
            continue
        if a.startswith("--config-env="):
            key = a.split("=", 1)[1].split("=", 1)[0]
            if RISKY_CONFIG_KEY.match(key):
                risky_hit = "git --config-env hook/alias config"
        elif len(a) > 2 and a[0] == "-" and a[1] in GIT_ATTACHED_SHORT:
            if a[1] == "c" and RISKY_CONFIG_KEY.match(a[2:].split("=", 1)[0]):
                risky_hit = "git -c hook/alias config"
        elif not a.startswith("-"):
            inv = GitInvocation(tuple(global_opts), a.lower(), args[i + 1 :])
            return inv, risky_hit
        global_opts.append(a)
        i += 1
    return GitInvocation(tuple(global_opts), "", args[i:]), risky_hit


def _has_short_flag(
    args: tuple[str, ...],
    chars: str,
    attached_skip: frozenset[str] = frozenset(),
) -> bool:
    """Return True if any short flag cluster before '--' contains a char in chars."""
    for a in args:
        if a == "--":
            return False
        if a.startswith("-") and not a.startswith("--") and len(a) > 1:
            for ch in a[1:]:
                if ch in chars:
                    return True
                if ch in attached_skip:
                    break
    return False


def _commit_skips_hooks(sub_args: tuple[str, ...]) -> bool:
    """Return True when git commit args carry --no-verify, --no-v.. prefix, or -n."""
    i, n = 0, len(sub_args)
    while i < n:
        a = sub_args[i]
        if a == "--":
            return False
        if a.startswith("--"):
            name = a.split("=", 1)[0]
            if name.startswith("--no-v") and "--no-verify".startswith(name):
                return True
            if name in COMMIT_VALUE_LONG and "=" not in a:
                i += 1
        elif a.startswith("-") and len(a) > 1:
            for j, ch in enumerate(a[1:], 1):
                if ch == "n":
                    return True
                if ch in COMMIT_ATTACHED_SHORT:
                    break
                if ch in COMMIT_VALUE_SHORT:
                    if j == len(a) - 1:
                        i += 1
                    break
        i += 1
    return False


def _is_branch_mutating(sub_args: tuple[str, ...]) -> bool:
    """Allow branch listing/filtering; block branch creation, deletion, or renaming."""
    if not sub_args:
        return False
    has_list, positional, i, n = False, [], 0, len(sub_args)
    while i < n:
        a = sub_args[i]
        if a in BRANCH_MUTATING_FLAGS or any(
            a.startswith(f + "=") for f in BRANCH_MUTATING_FLAGS
        ):
            return True
        if a.startswith("-") and not a.startswith("--") and any(
            c in "dDfMmCc" for c in a[1:]
        ):
            return True
        if a in ("-l", "--list"):
            has_list = True
        elif a in BRANCH_VALUE_FLAGS:
            i += 1
        elif not a.startswith("-"):
            positional.append(a)
        i += 1
    return bool(positional and not has_list)


def _check_git_config(sub_args: tuple[str, ...]) -> str | None:
    if any(a.lower() in CONFIG_READ_FLAGS for a in sub_args):
        return None
    positional = [a for a in sub_args if not a.startswith("-")]
    writes = any(a.lower() in CONFIG_WRITE_FLAGS for a in sub_args)
    if any(RISKY_CONFIG_KEY.match(a.split("=", 1)[0]) for a in positional) and (
        writes or len(positional) >= 2
    ):
        return "git config hook/alias key"
    return None


def _check_git_subcommand(sub: str, sub_args: tuple[str, ...]) -> str | None:
    """Return a rule name if the git subcommand and arguments are blocked."""
    if sub in GIT_BLOCKED_SUBS:
        help_only = sub_args and all(a in ("-h", "--help") for a in sub_args)
        return None if help_only else f"git {sub}"
    if sub == "commit" and _commit_skips_hooks(sub_args):
        return "git commit --no-verify"
    if sub == "reset" and any(
        a in ("--hard", "-hard", "--keep", "--merge") for a in sub_args
    ):
        return "git reset --hard/--keep/--merge"
    if sub == "tag" and (
        any(a in ("--delete", "--force") for a in sub_args)
        or _has_short_flag(sub_args, "df")
    ):
        return "git tag delete/force"
    if sub == "reflog" and any(a.lower() in ("expire", "delete") for a in sub_args):
        return "git reflog expire/delete"
    if sub == "config":
        return _check_git_config(sub_args)
    if sub == "clean" and ("--force" in sub_args or _has_short_flag(sub_args, "f")):
        return "git clean -f"
    if sub == "branch" and _is_branch_mutating(sub_args):
        return "git branch create/delete/move"
    if sub == "worktree" and (
        any(a == "--force" for a in sub_args) or _has_short_flag(sub_args, "Bf")
    ):
        return "git worktree force/-B"
    if sub == "restore":
        has_staged = "--staged" in sub_args or _has_short_flag(
            sub_args, "S", frozenset("s")
        )
        has_wt = "--worktree" in sub_args or _has_short_flag(
            sub_args, "W", frozenset("s")
        )
        return None if (has_staged and not has_wt) else "git restore"
    if sub == "stash" and any(a.lower() in ("drop", "clear", "pop") for a in sub_args):
        return "git stash drop/clear/pop"
    return None


def _peel_launchers(
    argv: tuple[str, ...], raw_argv: tuple[str, ...]
) -> tuple[tuple[str, ...], tuple[str, ...], list[str], str | None]:
    """Strip VAR=val assignments and command launchers, collecting env -S strings."""
    i, n, active, extra, risky = 0, len(argv), None, [], None
    while i < n:
        w = argv[i]
        m = ASSIGNMENT_RE.match(w)
        if m:
            if m.group(1).upper() in RISKY_ENV_NAMES:
                risky = "hook-skipping env var"
            i += 1
            continue
        base = cmd_base(w)
        if base in LAUNCHERS:
            active = base
            i += 1
            continue
        if active == "env" and w in ("-S", "--split-string"):
            if i + 1 < n:
                extra.append(argv[i + 1])
            i += 2
            continue
        if active == "env" and (
            w.startswith("--split-string=") or (w.startswith("-S") and len(w) > 2)
        ):
            extra.append(w.split("=", 1)[1] if "=" in w else w[2:])
            i += 1
            continue
        if active and w.startswith("-"):
            i += 2 if w in LAUNCHER_VALUE_FLAGS.get(active, ()) else 1
            continue
        break
    return argv[i:], raw_argv[i:], extra, risky


def _match_shell_flag(base: str, arg: str, raw: str) -> str | None:
    """Return attached command tail if arg/raw is a shell -c/Command flag, else None."""
    if m := SHELL_FLAG_RE.match(raw):
        return strip_quotes(m.group(2)).replace('\\"', '"') if m.group(2) else ""
    if base in POSIX_SHELLS:
        if POSIX_RUN_FLAG_RE.match(arg):
            return ""
        if m := POSIX_ATTACHED_FLAG_RE.match(raw):
            return strip_quotes(m.group(2)).replace('\\"', '"')
    return None


def _unwrap_shell(
    base: str, rest: tuple[str, ...], raw_rest: tuple[str, ...]
) -> tuple[list[str], bool]:
    """Extract inner command strings and whether a shell run flag was seen."""
    if base in ("start-process", "saps"):
        for j, w in enumerate(rest):
            if cmd_base(w) == "git":
                tail = [a for x in rest[j + 1 :] for a in x.split(",")]
                return [" ".join(["git", *tail])], False
        return [], False
    if base not in SHELLS:
        return [], False
    chunks, saw_flag = [], False
    for arg, raw in zip(rest, raw_rest, strict=True):
        if (tail := _match_shell_flag(base, arg, raw)) is not None:
            saw_flag = True
            if tail:
                chunks.append(tail)
            continue
        if saw_flag and not arg.startswith(("-", "/")):
            chunks.append(arg)
    return ([" ".join(chunks)] if saw_flag and chunks else []), saw_flag


def _check_inline_runner(rest: tuple[str, ...]) -> str | None:
    """Block inline python/node code that executes a blocked git command."""
    for idx, w in enumerate(rest):
        if w.lower() in INLINE_FLAGS:
            code = " ".join(rest[idx + 1 :])
            if not INLINE_EXEC_HINT.search(code):
                return None
            tokens = tuple(re.sub(r"[\"'\[\](),;]", " ", code).split())
            for j, tok in enumerate(tokens):
                if cmd_base(tok) == "git":
                    inv, g_hit = parse_git_invocation(tokens[j + 1 : j + 12])
                    if hit := (
                        g_hit or _check_git_subcommand(inv.subcommand, inv.sub_args)
                    ):
                        return hit
            return None
    return None


def _eval_simple_cmd(cmd: SimpleCommand, depth: int) -> str | None:
    """Evaluate one tokenized SimpleCommand (including launchers and wrappers)."""
    argv, raw_argv, env_splits, env_hit = _peel_launchers(cmd.argv, cmd.raw_argv)
    for sp in env_splits:
        if hit := _eval_dangerous_text(sp, depth + 1):
            return hit
    if not argv:
        return None
    base, rest, raw_rest = cmd_base(argv[0]), argv[1:], raw_argv[1:]
    inners, saw_shell_flag = _unwrap_shell(base, rest, raw_rest)
    for inner in inners:
        if hit := _eval_dangerous_text(inner, depth + 1):
            return hit
    if saw_shell_flag:
        return env_hit
    if base == "push" and any(
        a in ("--force", "-f") or a.startswith("--force-with-lease") for a in rest
    ):
        return "push --force"
    if base == "reset" and any(a in ("--hard", "-hard") for a in rest):
        return "reset --hard"
    if INLINE_RUNNERS.match(base):
        return _check_inline_runner(rest)
    if base == "git":
        inv, g_hit = parse_git_invocation(rest)
        return env_hit or g_hit or _check_git_subcommand(inv.subcommand, inv.sub_args)
    return None


def _eval_dangerous_text(text: str, depth: int = 0) -> str | None:
    """Evaluate shell text recursively up to MAX_WRAPPER_DEPTH for blocked git ops."""
    if depth > MAX_WRAPPER_DEPTH or not text:
        return None
    if RISKY_ENV_PS.search(text):
        return "hook-skipping env var"
    cmds, extra = tokenize_commands(text)
    for sub_cmd in extra:
        if hit := _eval_dangerous_text(sub_cmd, depth + 1):
            return hit
    for cmd in cmds:
        if hit := _eval_simple_cmd(cmd, depth):
            return hit
    return None


def match_dangerous_command(command: str) -> str | None:
    """Return the matched dangerous git rule name for command, or None if safe."""
    if not command or not isinstance(command, str):
        return None
    return _eval_dangerous_text(command, 0)

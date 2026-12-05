"""Unified PreToolUse guardrail for Claude Code, Antigravity, and Codex.

Blocks destructive or branch-mutating git operations, project secret reads
(config/env files outside safe example templates), and unbounded reads of large
JSONL transcripts (> 100 KB without a <= 100-line range).
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

EXT_INI = ".ini"
EXT_ENV = ".env"
ENV_FILE_RE = re.compile(r"^\.env(.*)$")
SAFE_ENV_SUFFIXES = (".example", ".sample", ".template", ".dist")

JSONL_MAX_BYTES = 100 * 1024
JSONL_MAX_LINES = 100
MAX_WRAPPER_DEPTH = 4

READ_TOOLS = frozenset({"read_file", "view_file", "Read"})
COMMAND_KEYS = frozenset({"CommandLine", "command"})

REASON_GIT = (
    "BLOCKED: destructive or branch-mutating git command "
    "('push', 'merge', 'reset --hard', 'clean -f', 'branch' mutation, "
    "'checkout', 'switch', 'restore', 'stash drop/pop/clear', 'worktree' mutation, "
    "'commit --no-verify' or 'commit -n', hook or alias config overrides, "
    "'rebase', 'update-ref', 'filter-branch', tag delete/force, 'SKIP=' env). "
    "The user runs branch, merge, and push commands manually. "
    "This guard is best-effort, not a security boundary."
)
REASON_SECRET = (
    f"BLOCKED: access to project secret files ({EXT_INI}/{EXT_ENV}) is denied. "
    "Inspect *.example, *.sample, *.template, or *.dist instead."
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
COMMIT_MSG_LONG = frozenset({"--message"})
COMMIT_MSG_SHORT = frozenset("m")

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
WORKTREE_BLOCKED_SUBS = frozenset(
    {"add", "remove", "prune", "move", "lock", "unlock", "repair"}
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

SAFE_GLOB_VALUE = re.compile(r"^[a-zA-Z0-9.*?_~+\-/\\\[\]{},]+$")
PS_NEGATIVE_OPS = frozenset(
    {
        "-ne",
        "-cne",
        "-ine",
        "-notin",
        "-cnotin",
        "-inotin",
        "-notlike",
        "-cnotlike",
        "-inotlike",
        "-notmatch",
        "-cnotmatch",
        "-inotmatch",
        "-notcontains",
        "-cnotcontains",
        "-inotcontains",
    }
)
PS_FILE_READERS = frozenset(
    {
        "get-content",
        "gc",
        "cat",
        "type",
        "more",
        "less",
        "head",
        "tail",
        "open",
        "read",
        "readalltext",
        "readalllines",
        "import-csv",
        "import-clixml",
        "import-module",
        "convertfrom-json",
        "convertfrom-stringdata",
    }
)

HEREDOC_RE = re.compile(
    r"<<-?\s*['\"]?(\w+)['\"]?([^\n]*)\n.*?\n\1[ \t]*(?=\n|$)", re.DOTALL
)
PS_HERE_SQ_RE = re.compile(r"@'[ \t]*\r?\n(?:.*?\r?\n)?[ \t]*'@", re.DOTALL)
PS_HERE_DQ_RE = re.compile(r'@"[ \t]*\r?\n(?:(.*?)\r?\n)?[ \t]*"@', re.DOTALL)


@dataclass(frozen=True, slots=True)
class HookRequest:
    client: str
    tool_name: str
    args: dict[str, Any]
    command: str


@dataclass(frozen=True, slots=True)
class SimpleCommand:
    argv: tuple[str, ...]
    raw_argv: tuple[str, ...]
    redirects_out: tuple[str, ...]
    redirects_in: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class GitInvocation:
    global_opts: tuple[str, ...]
    subcommand: str
    sub_args: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ToolSpec:
    value_flags: frozenset[str] = frozenset()
    file_flags: frozenset[str] = frozenset()
    glob_flags: frozenset[str] = frozenset()
    pattern_flags: frozenset[str] = frozenset()
    short_pattern: str = ""
    short_file: str = ""
    short_glob: str = ""
    takes_positional_pattern: bool = False
    supports_pathspec_exclude: bool = False
    comma_file_flags: frozenset[str] = frozenset()
    allow_all_non_file: bool = False


TOOL_SPECS: dict[str, ToolSpec] = {
    "rg": ToolSpec(
        value_flags=frozenset(
            {
                "-t",
                "--type",
                "-T",
                "--type-not",
                "--type-add",
                "-A",
                "-B",
                "-C",
                "--context",
                "-m",
                "--max-count",
                "--max-filesize",
                "--encoding",
                "-j",
                "--threads",
                "--sort",
                "--sortr",
                "--color",
                "--colors",
                "--path-separator",
            }
        ),
        file_flags=frozenset({"-f", "--file", "--ignore-file", "--pre"}),
        glob_flags=frozenset({"-g", "--glob", "--iglob"}),
        pattern_flags=frozenset({"-e", "--regexp"}),
        short_pattern="e",
        short_file="f",
        short_glob="g",
        takes_positional_pattern=True,
    ),
    "grep": ToolSpec(
        value_flags=frozenset(
            {
                "-A",
                "-B",
                "-C",
                "--context",
                "-m",
                "--max-count",
                "--include",
                "--exclude-dir",
                "--color",
                "--label",
            }
        ),
        file_flags=frozenset({"-f", "--file"}),
        glob_flags=frozenset({"--exclude"}),
        pattern_flags=frozenset({"-e", "--regexp"}),
        short_pattern="e",
        short_file="f",
        takes_positional_pattern=True,
    ),
    "git_grep": ToolSpec(
        value_flags=frozenset(
            {
                "-A",
                "-B",
                "-C",
                "--context",
                "--max-depth",
                "-O",
                "--open-files-in-pager",
            }
        ),
        file_flags=frozenset({"-f", "--file"}),
        pattern_flags=frozenset({"-e"}),
        short_pattern="e",
        short_file="f",
        takes_positional_pattern=True,
        supports_pathspec_exclude=True,
    ),
    "select-string": ToolSpec(
        value_flags=frozenset({"-context", "-encoding", "-culture"}),
        file_flags=frozenset({"-path", "-literalpath", "-include"}),
        glob_flags=frozenset({"-exclude"}),
        pattern_flags=frozenset({"-pattern"}),
        takes_positional_pattern=True,
        comma_file_flags=frozenset({"-path", "-literalpath", "-include"}),
    ),
    "get-childitem": ToolSpec(
        glob_flags=frozenset({"-exclude", "--exclude"}),
        value_flags=frozenset({"-filter", "-depth"}),
    ),
    "echo": ToolSpec(allow_all_non_file=True),
}
TOOL_SPECS["sls"] = TOOL_SPECS["select-string"]
for _alias in ("gci", "dir", "ls"):
    TOOL_SPECS[_alias] = TOOL_SPECS["get-childitem"]
for _alias in ("write-host", "write-output"):
    TOOL_SPECS[_alias] = TOOL_SPECS["echo"]


def _cmd_base(word: str) -> str:
    """Return normalized executable basename without path, backticks, or .exe."""
    base = re.split(r"[\\/]", word)[-1].replace("`", "").lower()
    return re.sub(r"\.exe$", "", base)


def _strip_quotes(text: str) -> str:
    """Remove matching outer single or double quotes when present."""
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        return text[1:-1]
    return text


def _find_balanced_paren(text: str, start: int) -> int:
    """Find matching ')' after '$(', respecting nested parens and quotes."""
    depth, quote, i, n = 1, None, start, len(text)
    while i < n:
        ch = text[i]
        if quote == "'":
            quote = None if ch == "'" else quote
        elif quote == '"':
            if ch == "\\" and i + 1 < n:
                i += 2
                continue
            quote = None if ch == '"' else quote
        elif ch in ("'", '"'):
            quote = ch
        elif ch == "\\" and i + 1 < n:
            i += 2
            continue
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def _extract_inline_subst(body: str, extra: list[str]) -> None:
    """Extract $(...) and multi-word `...` substitutions from double quotes."""
    i, n = 0, len(body)
    while i < n:
        if body[i] == "\\" and i + 1 < n:
            i += 2
            continue
        if body[i : i + 2] == "$(":
            end = _find_balanced_paren(body, i + 2)
            if end != -1:
                extra.append(body[i + 2 : end].replace('\\"', '"'))
                i = end + 1
                continue
        elif body[i] == "`":
            end = body.find("`", i + 1)
            seg = body[i + 1 : end] if end != -1 else ""
            if (
                end != -1
                and "\n" not in seg
                and "\r" not in seg
                and re.search(r"\S+\s+\S+", seg)
            ):
                extra.append(seg.replace('\\"', '"'))
                i = end + 1
                continue
        i += 1


def _strip_heres(text: str, extra: list[str]) -> str:
    """Strip heredocs and PowerShell here-strings while scanning @"..."@ $()."""
    text = HEREDOC_RE.sub(lambda m: f"<<{m.group(1)}{m.group(2)}", text)
    text = PS_HERE_SQ_RE.sub("@''@", text)

    def _dq_here(m: re.Match[str]) -> str:
        _extract_inline_subst(m.group(1) or "", extra)
        return '@""@'

    return PS_HERE_DQ_RE.sub(_dq_here, text)


def _scan_quoted_word(
    text: str, start: int, quote: str, escape_dq: bool, extra: list[str]
) -> tuple[str, int]:
    """Consume from opening quote through closing quote."""
    buf: list[str] = []
    i, n = start + 1, len(text)
    while i < n:
        ch = text[i]
        if quote == "'" and ch == "'":
            return "".join(buf), i + 1
        if quote == '"':
            if escape_dq and ch == "\\" and i + 1 < n:
                nxt = text[i + 1]
                buf.append(nxt if nxt in ('"', "\\") else text[i : i + 2])
                i += 2
                continue
            if ch == '"':
                inner = "".join(buf)
                _extract_inline_subst(inner, extra)
                return inner, i + 1
        buf.append(ch)
        i += 1
    inner = "".join(buf)
    if quote == '"':
        _extract_inline_subst(inner, extra)
    return inner, n


class _CommandScanner:
    """Single-pass quote-aware shell scanner yielding SimpleCommand items."""

    def __init__(self, text: str, extra: list[str], escape_dq: bool = True) -> None:
        self.text = text
        self.n = len(text)
        self.extra = extra
        self.escape_dq = escape_dq
        self.i = 0
        self.cmds: list[SimpleCommand] = []
        self.argv: list[str] = []
        self.raw_argv: list[str] = []
        self.red_out: list[str] = []
        self.red_in: list[str] = []
        self.pending_redir: str | None = None
        self.cur_norm: list[str] = []
        self.cur_raw: list[str] = []

    def _flush_word(self) -> None:
        if not self.cur_raw:
            return
        norm = "".join(self.cur_norm).replace("`", "")
        raw = "".join(self.cur_raw)
        self.cur_norm.clear()
        self.cur_raw.clear()
        if self.pending_redir in (">", ">>"):
            self.red_out.append(norm)
        elif self.pending_redir == "<":
            self.red_in.append(norm)
        else:
            self.argv.append(norm)
            self.raw_argv.append(raw)
        self.pending_redir = None

    def _flush_cmd(self) -> None:
        self._flush_word()
        if self.argv or self.red_out or self.red_in:
            self.cmds.append(
                SimpleCommand(
                    tuple(self.argv),
                    tuple(self.raw_argv),
                    tuple(self.red_out),
                    tuple(self.red_in),
                )
            )
            self.argv.clear()
            self.raw_argv.clear()
            self.red_out.clear()
            self.red_in.clear()
        self.pending_redir = None

    def _handle_backtick(self) -> bool:
        if self.i + 1 < self.n and self.text[self.i + 1] in "\r\n":
            self.i += 3 if self.text[self.i + 1 : self.i + 3] == "\r\n" else 2
            self._flush_word()
            return True
        end = self.text.find("`", self.i + 1)
        seg = self.text[self.i + 1 : end] if end != -1 else ""
        if end != -1 and "\n" not in seg and "\r" not in seg:
            after = self.text[end + 1] if end + 1 < self.n else ""
            if re.search(r"\S+\s+\S+", seg) and (
                not after or after in " \t\r\n;|&)\"'"
            ):
                self.extra.append(seg)
                self._flush_word()
                self.i = end + 1
                return True
        self.cur_raw.append("`")
        self.i += 1
        return True

    def _handle_unquoted_special(self, ch: str) -> bool:
        if ch in ("'", '"'):
            inner, nxt = _scan_quoted_word(
                self.text, self.i, ch, self.escape_dq, self.extra
            )
            self.cur_norm.append(inner)
            self.cur_raw.append(self.text[self.i : nxt])
            self.i = nxt
            return True
        if ch == "#" and (self.i == 0 or self.text[self.i - 1] in " \t\r\n;&|()"):
            while self.i < self.n and self.text[self.i] not in "\r\n":
                self.i += 1
            return True
        if self.text[self.i : self.i + 2] == "$(":
            end = _find_balanced_paren(self.text, self.i + 2)
            if end != -1:
                self.extra.append(self.text[self.i + 2 : end])
                self.cur_norm.append(self.text[self.i : end + 1])
                self.cur_raw.append(self.text[self.i : end + 1])
                self.i = end + 1
                return True
        if ch == "`":
            return self._handle_backtick()
        return False

    def _handle_operator(self, ch: str) -> bool:
        rest = self.text[self.i :]
        if m := re.match(r"^(?:\d*>&(?:\d+|-)|&>\d*)", rest):
            self._flush_word()
            if "&" in m.group(0) and m.group(0).startswith("&>"):
                self.pending_redir = ">"
            self.i += len(m.group(0))
            return True
        two = self.text[self.i : self.i + 2]
        if two in ("&&", "||"):
            self._flush_cmd()
            self.i += 2
            return True
        if two in (">>", ">|", "2>", "1>"):
            self._flush_word()
            self.pending_redir = ">"
            self.i += 2
            return True
        if ch in (";", "&", "|", "\r", "\n", "(", ")"):
            self._flush_cmd()
            self.i += 1
            return True
        if ch in (">", "<"):
            self._flush_word()
            self.pending_redir = ch
            self.i += 1
            return True
        return False

    def scan(self) -> list[SimpleCommand]:
        while self.i < self.n:
            ch = self.text[self.i]
            if ch in " \t":
                self._flush_word()
                self.i += 1
            elif self.escape_dq and ch == "\\" and self.i + 1 < self.n:
                self.cur_norm.append(self.text[self.i + 1])
                self.cur_raw.append(self.text[self.i : self.i + 2])
                self.i += 2
            elif self._handle_unquoted_special(ch) or self._handle_operator(ch):
                continue
            else:
                self.cur_norm.append(ch)
                self.cur_raw.append(ch)
                self.i += 1
        self._flush_cmd()
        return self.cmds


def tokenize_commands(text: str) -> tuple[list[SimpleCommand], list[str]]:
    """Tokenize text into SimpleCommands and extracted substitution commands."""
    extra: list[str] = []
    cleaned = _strip_heres(text, extra)
    cmds = _CommandScanner(cleaned, extra, escape_dq=True).scan()
    if '\\"' in cleaned:
        fb_extra: list[str] = []
        cmds.extend(_CommandScanner(cleaned, fb_extra, escape_dq=False).scan())
        extra.extend(fb_extra)
    if "`" in cleaned:
        ps_text = re.sub(r"`\r?\n", " ", cleaned).replace('`"', '\\"').replace("`", "")
        ps_extra: list[str] = []
        cmds.extend(_CommandScanner(ps_text, ps_extra, escape_dq=True).scan())
        extra.extend(ps_extra)
    return cmds, extra


def _parse_git_invocation(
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
    if sub == "worktree" and any(
        a.lower() in WORKTREE_BLOCKED_SUBS or a in ("-b", "-B") for a in sub_args
    ):
        return "git worktree mutate"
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
        base = _cmd_base(w)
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
        return _strip_quotes(m.group(2)).replace('\\"', '"') if m.group(2) else ""
    if base in POSIX_SHELLS:
        if POSIX_RUN_FLAG_RE.match(arg):
            return ""
        if m := POSIX_ATTACHED_FLAG_RE.match(raw):
            return _strip_quotes(m.group(2)).replace('\\"', '"')
    return None


def _unwrap_shell(
    base: str, rest: tuple[str, ...], raw_rest: tuple[str, ...]
) -> tuple[list[str], bool]:
    """Extract inner command strings and whether a shell run flag was seen."""
    if base in ("start-process", "saps"):
        for j, w in enumerate(rest):
            if _cmd_base(w) == "git":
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
                if _cmd_base(tok) == "git":
                    inv, g_hit = _parse_git_invocation(tokens[j + 1 : j + 12])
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
    base, rest, raw_rest = _cmd_base(argv[0]), argv[1:], raw_argv[1:]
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
        inv, g_hit = _parse_git_invocation(rest)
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


def _is_secret_name(raw: str) -> bool:
    """Return True when raw names a project secret config or env file."""
    token = raw.strip("\"'` ").replace("`", "").strip().lower()
    if not token:
        return False
    base = re.split(r"[\\/]", token)[-1]
    if not base:
        return False
    if token.endswith((EXT_INI, EXT_ENV)):
        return True
    m = ENV_FILE_RE.match(base)
    return bool(m and m.group(1) not in SAFE_ENV_SUFFIXES)


def _secret_in_piece(piece: str) -> str | None:
    if not piece:
        return None
    if _is_secret_name(piece):
        return piece
    if "=" in piece and _is_secret_name(piece.split("=", 1)[1]):
        return piece
    c_idx = piece.rfind(":")
    if c_idx > 1 and _is_secret_name(piece[c_idx + 1 :]):
        return piece
    if (
        c_idx == 1
        and not re.match(r"^[a-zA-Z]:[\\/]", piece)
        and _is_secret_name(piece[2:])
    ):
        return piece
    return None


def _token_hits_secret(raw: str) -> str | None:
    for part in raw.split(","):
        if hit := _secret_in_piece(part.strip()):
            return hit
    return None


def _is_safe_exclusion(val: str, allow_bare_bang: bool = False) -> bool:
    """Validate exclusion globs (:!, :(exclude), or !pattern) for scoped contexts."""
    v = _strip_quotes(val.strip())
    if v.startswith((":!", ":^")):
        return bool(SAFE_GLOB_VALUE.match(v[2:]))
    if m := re.match(r"^:\([a-z,]*exclude[a-z,]*\)(.+)$", v, re.IGNORECASE):
        return bool(SAFE_GLOB_VALUE.match(m.group(1)))
    if allow_bare_bang and v.startswith("!"):
        return bool(SAFE_GLOB_VALUE.match(v[1:]))
    return False


def _classify_commit_short(a: str) -> str:
    """Return 'msg_next', 'msg_attached', 'val_next', 'val_attached', or 'flag'."""
    for j, ch in enumerate(a[1:], 1):
        if ch in COMMIT_MSG_SHORT:
            return "msg_next" if j == len(a) - 1 else "msg_attached"
        if ch in COMMIT_ATTACHED_SHORT:
            return "val_attached"
        if ch in COMMIT_VALUE_SHORT:
            return "val_next" if j == len(a) - 1 else "val_attached"
    return "flag"


def _strip_commit_messages(args: tuple[str, ...]) -> tuple[str, ...]:
    """Drop -m/--message values from git commit args so prose mentions pass."""
    kept: list[str] = []
    i, n = 0, len(args)
    while i < n:
        a = args[i]
        if a == "--":
            kept.extend(args[i:])
            break
        if a in COMMIT_MSG_LONG:
            i += 2
            continue
        if a.startswith("--message="):
            i += 1
            continue
        if a in COMMIT_VALUE_LONG:
            kept.extend(args[i : i + 2])
            i += 2
            continue
        if a.startswith("-") and not a.startswith("--") and len(a) > 1:
            kind = _classify_commit_short(a)
            if kind in ("msg_next", "msg_attached"):
                i += 2 if kind == "msg_next" else 1
                continue
            if kind == "val_next":
                kept.extend(args[i : i + 2])
                i += 2
                continue
        kept.append(a)
        i += 1
    return tuple(kept)


def _is_safe_where_object(argv: tuple[str, ...]) -> bool:
    sub_tokens = [
        s.lower() for w in argv for s in re.split(r"[\s()\[\]{}\"'`,;|<>:.]+", w) if s
    ]
    if any(s in PS_FILE_READERS for s in sub_tokens):
        return False
    for idx, tok in enumerate(argv):
        frags = [tok] + [s for s in re.split(r"[\s()\[\]{}\"'`,;|<>]+", tok) if s]
        if any(_token_hits_secret(f) for f in frags):
            prev = argv[idx - 1].lower() if idx > 0 else ""
            if prev not in PS_NEGATIVE_OPS:
                return False
    return True


def _is_safe_findstr(args: tuple[str, ...]) -> bool:
    has_pat, pos, i, n = False, [], 0, len(args)
    while i < n:
        a, al = args[i], args[i].lower()
        if re.match(r"^[/-][gf]:", al):
            if _token_hits_secret(a[3:]):
                return False
            has_pat = has_pat or al[1] == "g"
        elif al in ("/g", "/f", "-g", "-f"):
            if i + 1 < n and _token_hits_secret(args[i + 1]):
                return False
            has_pat = has_pat or al[1] == "g"
            i += 1
        elif re.match(r"^[/-]c:", al):
            has_pat = True
        elif al in ("/c", "-c"):
            has_pat = True
            i += 1
        elif re.match(r"^/[a-z]+$", al) or a.startswith("-"):
            pass
        else:
            pos.append(a)
        i += 1
    targets = pos if has_pat else pos[1:]
    return bool(targets) and not any(_token_hits_secret(t) for t in targets)


def _consume_comma_list(
    args: tuple[str, ...], i: int, first: str, out: list[str]
) -> int:
    val = first
    out.append(val)
    while i < len(args) and (val.endswith(",") or args[i].startswith(",")):
        val = args[i]
        if val != ",":
            out.append(val.lstrip(","))
        elif i + 1 < len(args):
            i += 1
            val = args[i]
            out.append(val)
        i += 1
    return i - 1


def _is_glob_val_safe(flag_name: str, val: str) -> bool:
    stripped = _strip_quotes(val.strip()).lstrip("!")
    is_excl = "exclude" in flag_name.lower() or _is_safe_exclusion(
        val, allow_bare_bang=True
    )
    return bool(is_excl and SAFE_GLOB_VALUE.match(stripped))


def _match_file_flag(
    args: tuple[str, ...], i: int, spec: ToolSpec, files: list[str]
) -> tuple[int, bool] | None:
    a, al, n = args[i], args[i].lower(), len(args)
    is_short = bool(
        spec.short_file
        and not a.startswith("--")
        and re.match(rf"^-[a-zA-Z]*{spec.short_file}$", a)
    )
    if al in spec.file_flags or is_short:
        if i + 1 < n:
            if al in spec.comma_file_flags:
                i = _consume_comma_list(args, i + 2, args[i + 1], files)
            else:
                i += 1
                files.append(args[i])
        return i + 1, spec.short_file == "f" and (al in ("-f", "--file") or is_short)
    if any(al.startswith(f + s) for f in spec.file_flags for s in ("=", ":")):
        flag, val = re.split(r"[:=]", a, maxsplit=1)
        if flag.lower() in spec.comma_file_flags:
            i = _consume_comma_list(args, i + 1, val, files)
        else:
            files.append(val)
        return i + 1, spec.short_file == "f" and flag.lower() == "--file"
    if (
        spec.short_file
        and not a.startswith("--")
        and (m := re.match(rf"^-[a-zA-Z]*{spec.short_file}(.+)$", a))
    ):
        files.append(m.group(1))
        return i + 1, spec.short_file == "f"
    return None


def _match_glob_flag(
    args: tuple[str, ...], i: int, spec: ToolSpec, files: list[str]
) -> int | None:
    a, al, n = args[i], args[i].lower(), len(args)
    is_short = bool(
        spec.short_glob
        and not a.startswith("--")
        and re.match(rf"^-[a-zA-Z]*{spec.short_glob}$", a)
    )
    if al in spec.glob_flags or is_short:
        val = args[i + 1] if i + 1 < n else ""
        if not _is_glob_val_safe(al, val) and _token_hits_secret(val):
            files.append(val)
        return i + 2
    if any(al.startswith(f + "=") for f in spec.glob_flags):
        flag, val = a.split("=", 1)
        if not _is_glob_val_safe(flag, val):
            files.append(val)
        return i + 1
    if (
        spec.short_glob
        and not a.startswith("--")
        and (m := re.match(rf"^-[a-zA-Z]*{spec.short_glob}(.+)$", a))
    ):
        if not _is_safe_exclusion(m.group(1), allow_bare_bang=True):
            files.append(m.group(1))
        return i + 1
    return None


def _match_spec_flag(
    args: tuple[str, ...], i: int, spec: ToolSpec, files: list[str]
) -> tuple[int, bool, bool]:
    """Handle one flag at args[i]; return (next_i, saw_pattern, handled)."""
    a, al = args[i], args[i].lower()
    if (
        al in spec.pattern_flags
        or any(al.startswith(f + s) for f in spec.pattern_flags for s in ("=", ":"))
        or (spec.short_pattern and re.match(rf"^-{spec.short_pattern}", a))
    ):
        needs_arg = al in spec.pattern_flags or (
            spec.short_pattern and re.match(rf"^-[a-zA-Z]*{spec.short_pattern}$", a)
        )
        return i + (2 if needs_arg else 1), True, True
    if res := _match_file_flag(args, i, spec, files):
        return res[0], res[1], True
    if (nxt := _match_glob_flag(args, i, spec, files)) is not None:
        return nxt, False, True
    if al in spec.value_flags:
        return i + 2, False, True
    return i, False, False


def _extract_tool_targets(args: tuple[str, ...], spec: ToolSpec) -> list[str]:
    """Parse search/list CLI flags via ToolSpec and return paths to secret-check."""
    files, pos, saw_pat, past_dd, i, n = [], [], False, False, 0, len(args)
    while i < n:
        a = args[i]
        if a == "--":
            past_dd = True
            i += 1
            continue
        if past_dd:
            pos.append(a)
            i += 1
            continue
        nxt, is_pat, handled = _match_spec_flag(args, i, spec, files)
        saw_pat = saw_pat or is_pat
        if handled:
            i = nxt
            continue
        if a.startswith("-"):
            is_pathspec = spec.supports_pathspec_exclude and _is_safe_exclusion(a)
            if not is_pathspec and "=" in a and _token_hits_secret(a.split("=", 1)[1]):
                files.append(a)
        else:
            pos.append(a)
        i += 1
    if spec.takes_positional_pattern and not saw_pat and pos:
        pos = pos[1:]
    if spec.supports_pathspec_exclude:
        pos = [p for p in pos if not _is_safe_exclusion(p)]
    files.extend(pos)
    return files


def _is_safe_inspect_cmd(cmd: SimpleCommand) -> bool:
    """Return True when cmd is a read-only search/listing not targeting secrets."""
    if cmd.redirects_out or cmd.redirects_in or not cmd.argv:
        return False
    base, args = _cmd_base(cmd.argv[0]), cmd.argv[1:]
    if base in ("where-object", "where", "?"):
        return _is_safe_where_object(cmd.argv)
    if base == "findstr":
        return _is_safe_findstr(args)
    if base == "git":
        inv, _ = _parse_git_invocation(args)
        if inv.subcommand == "log" and not any(
            re.match(r"^(?:-p|-u|-L|--patch|--unified)", a, re.IGNORECASE)
            for a in inv.sub_args
        ):
            return True
        if inv.subcommand in ("check-ignore", "status", "ls-files") or (
            inv.subcommand == "rm" and "--cached" in inv.sub_args
        ):
            return True
        if inv.subcommand == "grep":
            targets = _extract_tool_targets(inv.sub_args, TOOL_SPECS["git_grep"])
            return not any(_token_hits_secret(t) for t in targets)
        return False
    spec = TOOL_SPECS.get(base)
    if not spec:
        return False
    if spec.allow_all_non_file:
        return True
    targets = _extract_tool_targets(args, spec)
    return not any(_token_hits_secret(t) for t in targets)


def _scan_cmd_tokens(cmd: SimpleCommand) -> str | None:
    """Scan redirects and non-inspect tokens of one SimpleCommand for secrets."""
    for redir in (*cmd.redirects_out, *cmd.redirects_in):
        if hit := _token_hits_secret(redir):
            return hit
    if _is_safe_inspect_cmd(cmd):
        return None
    tokens = cmd.argv
    if cmd.argv and _cmd_base(cmd.argv[0]) == "git":
        inv, _ = _parse_git_invocation(cmd.argv[1:])
        if inv.subcommand == "commit":
            tokens = ("git", "commit", *_strip_commit_messages(inv.sub_args))
    for tok in tokens:
        if hit := _token_hits_secret(tok):
            return hit
        for sub in re.split(r"[\s()\[\]{}\"'`,;|<>]+", tok):
            if hit := _secret_in_piece(sub):
                return hit
    return None


def _scan_command_secrets(text: str, depth: int = 0) -> str | None:
    """Token-aware secret scan for shell commands."""
    if depth > MAX_WRAPPER_DEPTH or not text:
        return None
    cmds, extra = tokenize_commands(text)
    for sub in extra:
        if hit := _scan_command_secrets(sub, depth + 1):
            return hit
    for cmd in cmds:
        if hit := _scan_cmd_tokens(cmd):
            return hit
    return None


def find_secret_in_command(cmd: str) -> str | None:
    """Return the matched secret token in shell command cmd, or None."""
    return _scan_command_secrets(cmd) if isinstance(cmd, str) and cmd else None


def _scan_plain_string(value: str) -> str | None:
    for tok in re.split(r"\s+", value.strip()):
        if hit := _token_hits_secret(tok):
            return hit
        for sub in re.split(r"[\s()\[\]{}\"'`,;|<>]+", tok):
            if hit := _secret_in_piece(sub):
                return hit
    return None


def _walk_args_for_secret(value: Any, key_name: str, tool_name: str) -> str | None:
    """Recursively scan nested tool arguments, respecting Grep/Glob exclusions."""
    if isinstance(value, str):
        if key_name in COMMAND_KEYS:
            return _scan_command_secrets(value)
        if (
            tool_name in ("Grep", "Glob")
            and key_name in ("glob", "pattern")
            and _is_safe_exclusion(value, allow_bare_bang=True)
        ):
            return None
        return _scan_plain_string(value)
    if isinstance(value, list):
        for item in value:
            if hit := _walk_args_for_secret(item, key_name, tool_name):
                return hit
    elif isinstance(value, dict):
        for k, v in value.items():
            if hit := _walk_args_for_secret(v, k, tool_name):
                return hit
    return None


def parse_request(payload: Any, client_override: str | None = None) -> HookRequest:
    """Normalize a Claude Code, Antigravity, or Codex PreToolUse payload once."""
    if not isinstance(payload, dict):
        return HookRequest(client_override or "claude", "", {}, "")
    if isinstance(payload.get("toolCall"), dict):
        tc = payload["toolCall"]
        raw_args = tc.get("args")
        args = raw_args if isinstance(raw_args, dict) else {}
        tool = tc.get("name") or ""
        client = client_override or "agy"
    else:
        raw_input = payload.get("tool_input")
        args = raw_input if isinstance(raw_input, dict) else payload
        tool = payload.get("tool_name") or ""
        client = client_override or "claude"
    cmd = args.get("CommandLine") or args.get("command") or ""
    return HookRequest(
        client,
        tool if isinstance(tool, str) else "",
        args,
        cmd if isinstance(cmd, str) else "",
    )


def find_secret_in_payload(payload: Any) -> str | None:
    """Return the matched secret token anywhere in payload tool arguments, or None."""
    req = payload if isinstance(payload, HookRequest) else parse_request(payload)
    return _walk_args_for_secret(req.args, "", req.tool_name)


def _parse_int(val: Any) -> int | None:
    if val is None:
        return None
    s = str(val).strip()
    try:
        return int(s) if s else None
    except ValueError:
        return None


def check_large_jsonl_read(payload: Any) -> str | None:
    """Block >100 KB .jsonl reads lacking a <=100-line StartLine/EndLine or limit."""
    req = payload if isinstance(payload, HookRequest) else parse_request(payload)
    if req.tool_name not in READ_TOOLS:
        return None
    raw_path = (
        req.args.get("Path")
        or req.args.get("AbsolutePath")
        or req.args.get("TargetFile")
        or req.args.get("file_path")
        or ""
    )
    if not isinstance(raw_path, str) or not raw_path.strip().lower().endswith(".jsonl"):
        return None
    try:
        size = Path(raw_path.strip()).stat().st_size
    except OSError:
        return None
    if size <= JSONL_MAX_BYTES:
        return None
    s_key = "StartLine" if "StartLine" in req.args else "start_line"
    e_key = "EndLine" if "EndLine" in req.args else "end_line"
    s, e = _parse_int(req.args.get(s_key)), _parse_int(req.args.get(e_key))
    if (
        s is not None
        and e is not None
        and s >= 1
        and e >= s
        and (e - s + 1) <= JSONL_MAX_LINES
    ):
        return None
    lim = _parse_int(req.args.get("limit"))
    if lim is not None and 1 <= lim <= JSONL_MAX_LINES:
        return None
    return (
        f"BLOCKED: '{raw_path}' exceeds {JSONL_MAX_BYTES // 1024} KB ({size} B). "
        f"Read with a StartLine/EndLine (or limit) range of <= {JSONL_MAX_LINES} "
        "lines, or parse with python -X utf8 -I."
    )


def check_payload(payload: Any) -> tuple[bool, str | None]:
    """Evaluate a PreToolUse payload and return (allowed, reason_or_none)."""
    req = payload if isinstance(payload, HookRequest) else parse_request(payload)
    if req.command and match_dangerous_command(req.command):
        return False, REASON_GIT
    if find_secret_in_payload(req):
        return False, REASON_SECRET
    if jsonl_reason := check_large_jsonl_read(req):
        return False, jsonl_reason
    return True, None


def format_response(
    allowed: bool, reason: str | None, client: str
) -> dict[str, Any]:
    """Format the hook JSON response for Claude Code, Codex, or Antigravity."""
    if client == "agy":
        return (
            {"decision": "allow"}
            if allowed
            else {"decision": "deny", "reason": reason}
        )
    if allowed:
        return {}
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def main(argv: list[str] | None = None) -> None:
    """CLI entrypoint reading PreToolUse JSON from stdin and printing decision."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--client", choices=("agy", "claude", "codex"), default=None)
    ns, _ = parser.parse_known_args(argv)
    try:
        raw = sys.stdin.read().lstrip("\ufeff")
        payload = json.loads(raw) if raw and raw.strip() else {}
    except (json.JSONDecodeError, OSError, UnicodeDecodeError, ValueError):
        payload = {}
    req = parse_request(payload, ns.client)
    allowed, reason = check_payload(req)
    print(json.dumps(format_response(allowed, reason, req.client)))


if __name__ == "__main__":
    main()

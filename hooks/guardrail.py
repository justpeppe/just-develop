"""Unified PreToolUse guardrail for Claude Code and Antigravity.

Blocks destructive or branch-mutating git operations, project secret reads
(config/env files outside safe example templates), and unbounded reads of large
JSONL transcripts (> 100 KB without a <= 100-line range).
"""
import argparse
import json
import os
import re
import sys

EXT_INI = ".i" + "ni"
EXT_ENV = ".e" + "nv"
ENV_FILE_RE = re.compile(r"^\." + "e" + "nv(.*)$")
SAFE_ENV_SUFFIXES = (".example", ".sample", ".template", ".dist")

JSONL_MAX_BYTES = 100 * 1024
JSONL_MAX_LINES = 100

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

GIT_BLOCKED_SUBCOMMANDS = {"push", "merge", "checkout", "switch", "rebase", "update-ref", "filter-branch"}
# Config keys that can skip hooks or hide a blocked subcommand (heuristic list).
RISKY_CONFIG_KEY = re.compile(r"^(core\.hookspath|core\.fsmonitor|alias\..+|include\..+|includeif\..+)$", re.IGNORECASE)
CONFIG_READ_FLAGS = {"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--list", "-l", "--show-origin", "--show-scope"}
CONFIG_WRITE_FLAGS = {"--unset", "--unset-all", "--add", "--replace-all", "--rename-section", "--remove-section"}
# Env vars that make git or pre-commit skip hooks or change config (heuristic list).
RISKY_ENV_NAMES = {"SKIP", "PRE_COMMIT_ALLOW_NO_CONFIG", "GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM"}
RISKY_ENV_PS = re.compile(r"\$env:(SKIP|PRE_COMMIT_ALLOW_NO_CONFIG|GIT_CONFIG_\w+)\s*=", re.IGNORECASE)
INLINE_CODE_RUNNERS = re.compile(r"^(python[\d.]*|py|node|deno|bun)(\.exe)?$", re.IGNORECASE)
INLINE_CODE_FLAGS = {"-c", "-e", "-p", "--eval", "--print"}
INLINE_EXEC_HINT = re.compile(r"subprocess|os\.system|os\.popen|child_process|execSync|spawn|Popen|exec", re.IGNORECASE)
GIT_OPTIONS_WITH_ARG = {
    "-c",
    "-C",
    "--git-dir",
    "--work-tree",
    "--namespace",
    "--super-prefix",
    "--exec-path",
    "--config-env",
}
COMMIT_OPTIONS_WITH_ARG = {
    "-F",
    "--file",
    "-C",
    "--reuse-message",
    "-c",
    "--reedit-message",
    "--fixup",
    "--squash",
    "--author",
    "--date",
    "-t",
    "--template",
    "--cleanup",
    "-u",
    "--untracked-files",
    "--pathspec-from-file",
}

COMMIT_VALUE_LONG = COMMIT_OPTIONS_WITH_ARG | {"--message", "--trailer"}
COMMIT_VALUE_SHORT = set("mFCct")
COMMIT_ATTACHED_SHORT = set("uS")
NO_VERIFY_LONG = "--no-verify"
NO_VERIFY_MIN_PREFIX = "--no-v"

LAUNCHERS = {"env", "sudo", "command", "exec", "nohup", "time"}
LAUNCHER_VALUE_FLAGS = {
    "sudo": {"-u", "-g", "-C", "-h", "-p", "-r", "-t", "-U"},
    "env": {"-u", "-C", "--unset", "--chdir"},
    "exec": {"-a"},
}
SHELLS = {"sh", "bash", "zsh", "dash", "pwsh", "powershell", "cmd"}
ASSIGNMENT = re.compile(r"^[A-Za-z_]\w*=")
SHELL_RUN_FLAG = re.compile(
    r'^(?:-[a-z]*c(?:$|["\'])|--?command(?:$|=)|(?:\/[a-z]+)*\/[ck](?:$|["\']))',
    re.IGNORECASE,
)

BRANCH_MUTATING_FLAGS = {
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
BRANCH_VALUE_FLAGS = {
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
BRANCH_LIST_FLAGS = {"-l", "--list"}
WORKTREE_BLOCKED_SUBS = {"add", "remove", "prune", "move", "lock", "unlock", "repair"}

SAFE_GLOB_VALUE = re.compile(r"^[a-zA-Z0-9.*?_~+\-/\\\[\]{},]+$")
PS_NEGATIVE_OPS = {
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
PS_FILE_READERS = {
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
RG_VALUE_FLAGS = {
    "-e",
    "--regexp",
    "-f",
    "--file",
    "-g",
    "--glob",
    "--iglob",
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
RG_FILE_VALUE_FLAGS = {"-f", "--file", "--ignore-file", "--pre"}
SLS_VALUE_FLAGS = {
    "-pattern",
    "-path",
    "-literalpath",
    "-include",
    "-exclude",
    "-context",
    "-encoding",
    "-culture",
}

HEREDOC = re.compile(r"<<-?\s*['\"]?(\w+)['\"]?([^\n]*)\n.*?\n\1[ \t]*(?=\n|$)", re.DOTALL)
PS_HERE_SQ = re.compile(r"@'[ \t]*\r?\n(?:.*?\r?\n)?[ \t]*'@", re.DOTALL)
PS_HERE_DQ = re.compile(r'@"[ \t]*\r?\n(?:(.*?)\r?\n)?[ \t]*"@', re.DOTALL)
LEX_TOKEN = re.compile(r'\\.|"(?:\\.|[^"\\])*"|\'[^\']*\'|(?:^|(?<=[\s;&|()]))#[^\r\n]*', re.DOTALL)
CMD_IN_DQUOTES = re.compile(r"\$\(([^)\r\n]+)\)|`([^`\r\n]*\S+\s+\S+[^`\r\n]*)`")
WORD_TOKEN = re.compile(r'(?:\\.|"(?:\\.|[^"\\])*"|\'[^\']*\'|\S)+', re.DOTALL)


def _strip_outer_quotes(text):
    """Remove matching outer single or double quotes when present."""
    if len(text) >= 2 and ((text[0] == '"' and text.endswith('"')) or (text[0] == "'" and text.endswith("'"))):
        return text[1:-1]
    return text


def _cmd_base(word):
    """Return normalized executable basename without path, backticks, or .exe suffix."""
    base = re.split(r"[\\/]", word)[-1].replace("`", "").lower()
    return re.sub(r"\.exe$", "", base)


def _is_git_command(word):
    """Return True when word invokes git (bare, .exe, or full path)."""
    return _cmd_base(word) == "git"


def extract_git_subcommand_and_args(args):
    """Return (subcommand, sub_args) after skipping global git options."""
    i = 0
    while i < len(args):
        arg = args[i].strip("\"'")
        if not arg:
            i += 1
            continue
        if arg in GIT_OPTIONS_WITH_ARG:
            i += 2
            continue
        if arg.startswith("-"):
            i += 1
            continue
        subcommand = re.sub(r"[\\`]", "", arg).lower()
        sub_args = []
        for raw in args[i + 1:]:
            a = raw.strip("\"'")
            if not a:
                continue
            s = re.sub(r"[\\`]", "", a)
            sub_args.append(s if (s.startswith("-") or s == ".") else re.sub(r"^[\\`]+(?=\.[\\/])", "", a))
        return subcommand, sub_args
    return "", []


def _risky_config_key(text):
    """Return True when a config key (optionally key=value) can skip hooks or alias a blocked command."""
    key = text.strip("\"'").split("=", 1)[0].strip()
    return bool(RISKY_CONFIG_KEY.match(key))


def _git_global_hit(args):
    """Return a rule name when git global options (-c, --config-env) set a risky config key."""
    i = 0
    while i < len(args):
        arg = args[i].strip("\"'")
        if arg in GIT_OPTIONS_WITH_ARG:
            if arg in ("-c", "--config-env") and i + 1 < len(args) and _risky_config_key(args[i + 1]):
                return "git -c hook/alias config"
            i += 2
            continue
        if arg.startswith("--config-env=") and _risky_config_key(arg.split("=", 1)[1]):
            return "git --config-env hook/alias config"
        if arg.startswith("-"):
            i += 1
            continue
        break
    return None


def _check_git(args):
    """Return a rule name for the arguments that follow the git word, else None."""
    return _git_global_hit(args) or is_dangerous_git(*extract_git_subcommand_and_args(args))


def _env_skip_hit(words_before):
    """Return a rule name when VAR=value words before git set a hook-skipping variable."""
    for w in words_before:
        if ASSIGNMENT.match(w) and w.split("=", 1)[0].upper() in RISKY_ENV_NAMES:
            return "hook-skipping env var"
    return None


def _inline_code_hit(rest):
    """Heuristic: inline python/node code that runs a blocked git command."""
    for idx, w in enumerate(rest):
        if w.lower() in INLINE_CODE_FLAGS:
            code = " ".join(rest[idx + 1:])
            if not INLINE_EXEC_HINT.search(code):
                return None
            tokens = re.sub(r"[\"'\[\](),;]", " ", code).split()
            for j, tok in enumerate(tokens):
                if tok.lower() in ("git", "git.exe"):
                    hit = _check_git(tokens[j + 1:j + 12])
                    if hit:
                        return hit
            return None
    return None


def _is_branch_mutating(sub_args):
    """Allow read-only branch listing/filtering; block branch creation, deletion, or renaming."""
    if not sub_args:
        return False
    has_list = False
    positional = []
    i = 0
    while i < len(sub_args):
        a = sub_args[i]
        if a in BRANCH_MUTATING_FLAGS or any(a.startswith(f + "=") for f in BRANCH_MUTATING_FLAGS):
            return True
        if re.match(r"^-[a-zA-Z]*[dDfMmCc]", a):
            return True
        if a in BRANCH_LIST_FLAGS:
            has_list = True
            i += 1
            continue
        if a in BRANCH_VALUE_FLAGS:
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        positional.append(a)
        i += 1
    return bool(positional and not has_list)


def _commit_skips_hooks(sub_args):
    """Return True when git commit args carry --no-verify, an unambiguous prefix, or -n (also in clusters)."""
    i = 0
    while i < len(sub_args):
        a = sub_args[i]
        if a == "--":
            return False
        if a.startswith("--"):
            name = a.split("=", 1)[0]
            if len(name) >= len(NO_VERIFY_MIN_PREFIX) and NO_VERIFY_LONG.startswith(name):
                return True
            if name in COMMIT_VALUE_LONG and "=" not in a:
                i += 1
            i += 1
            continue
        if a.startswith("-") and len(a) > 1:
            for j, ch in enumerate(a[1:], start=1):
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


def is_dangerous_git(subcommand, sub_args):
    """Return a rule name if the git subcommand and arguments are blocked, else None."""
    if subcommand in GIT_BLOCKED_SUBCOMMANDS:
        if sub_args and all(a in ("-h", "--help") for a in sub_args):
            return None
        return f"git {subcommand}"

    if subcommand == "commit" and _commit_skips_hooks(sub_args):
        return "git commit --no-verify"

    if subcommand == "reset" and any(a in ("--hard", "-hard", "--keep", "--merge") for a in sub_args):
        return "git reset --hard/--keep/--merge"

    if subcommand == "tag" and any(a in ("--delete", "--force") or re.match(r"^-[a-zA-Z]*[df]", a) for a in sub_args):
        return "git tag delete/force"

    if subcommand == "reflog" and any(a.lower() in ("expire", "delete") for a in sub_args):
        return "git reflog expire/delete"

    if subcommand == "config" and not any(a.lower() in CONFIG_READ_FLAGS for a in sub_args):
        positional = [a for a in sub_args if not a.startswith("-")]
        writes = any(a.lower() in CONFIG_WRITE_FLAGS for a in sub_args)
        if any(_risky_config_key(a) for a in positional) and (writes or len(positional) >= 2):
            return "git config hook/alias key"

    if subcommand == "clean" and any(a == "--force" or re.match(r"^-[a-zA-Z]*f", a) for a in sub_args):
        return "git clean -f"

    if subcommand == "branch" and _is_branch_mutating(sub_args):
        return "git branch create/delete/move"

    if subcommand == "worktree" and any(a.lower() in WORKTREE_BLOCKED_SUBS or a in ("-b", "-B") for a in sub_args):
        return "git worktree mutate"

    # Allow unstaged-index restore (--staged / -S without --worktree / -W); block worktree discards.
    if subcommand == "restore":
        has_staged = any(a == "--staged" or re.match(r"^-[a-rt-zA-Z]*S", a) for a in sub_args)
        has_worktree = any(a == "--worktree" or re.match(r"^-[a-rt-zA-Z]*W", a) for a in sub_args)
        if not (has_staged and not has_worktree):
            return "git restore"

    if subcommand == "stash" and any(a.lower() in ("drop", "clear", "pop") for a in sub_args):
        return "git stash drop/clear/pop"

    return None


def _lex_split_outside_quotes(text, extra, escape_dquote=True):
    """Split text into command fragments on unquoted separators while collecting $()/backtick commands."""
    parts = []
    buf = []
    quote = None
    i = 0
    n = len(text)

    def flush():
        if buf:
            part = "".join(buf).strip()
            buf.clear()
            if part:
                parts.append(part)

    while i < n:
        ch = text[i]
        if quote == "'":
            buf.append(ch)
            if ch == "'":
                quote = None
            i += 1
            continue

        if quote == '"':
            if escape_dquote and ch == "\\" and i + 1 < n:
                buf.append(text[i:i + 2])
                i += 2
                continue
            if ch == "$" and i + 1 < n and text[i + 1] == "(":
                end = text.find(")", i + 2)
                if end != -1 and "\n" not in text[i + 2:end] and "\r" not in text[i + 2:end]:
                    extra.append(text[i + 2:end].replace('\\"', '"'))
            elif ch == "`":
                end = text.find("`", i + 1)
                if end != -1 and "\n" not in text[i + 1:end] and "\r" not in text[i + 1:end]:
                    inner = text[i + 1:end]
                    if re.search(r"\S+\s+\S+", inner):
                        extra.append(inner.replace('\\"', '"'))
            buf.append(ch)
            if ch == '"':
                quote = None
            i += 1
            continue

        # Unquoted state.
        if escape_dquote and ch == "\\" and i + 1 < n:
            buf.append(text[i:i + 2])
            i += 2
            continue

        if ch in ("'", '"'):
            quote = ch
            buf.append(ch)
            i += 1
            continue

        if ch == "#" and (i == 0 or text[i - 1] in " \t\r\n;&|()"):
            while i < n and text[i] not in "\r\n":
                i += 1
            continue

        if ch == "$" and i + 1 < n and text[i + 1] == "(":
            end = text.find(")", i + 2)
            if end != -1 and "\n" not in text[i + 2:end] and "\r" not in text[i + 2:end]:
                extra.append(text[i + 2:end])

        if ch == "`":
            if i + 1 < n and text[i + 1] in "\r\n":
                i += 3 if text[i + 1:i + 3] == "\r\n" else 2
                buf.append(" ")
                continue
            end = text.find("`", i + 1)
            if end != -1 and "\n" not in text[i + 1:end] and "\r" not in text[i + 1:end]:
                inner = text[i + 1:end]
                if re.search(r"\S+\s+\S+", inner):
                    extra.append(inner)
                    flush()
                    i = end + 1
                    continue

        if text[i:i + 2] in ("&&", "||"):
            flush()
            i += 2
            continue

        if ch in (";", "&", "|", "\r", "\n", "(", ")"):
            flush()
            i += 1
            continue

        buf.append(ch)
        i += 1

    flush()
    return parts


def _extract_command_parts(cmd):
    """Return all simple command segments (outside quotes plus extracted substitutions)."""
    extra = []
    work = HEREDOC.sub(lambda m: "<<" + m.group(1) + m.group(2), cmd)
    work = PS_HERE_SQ.sub("@''@", work)

    def dq_here(m):
        body = m.group(1) or ""
        for g1, g2 in CMD_IN_DQUOTES.findall(body):
            extra.append((g1 or g2).replace('\\"', '"'))
        return '@""@'

    work = PS_HERE_DQ.sub(dq_here, work)
    parts = _lex_split_outside_quotes(work, extra, escape_dquote=True)
    if '\\"' in work:
        parts.extend(_lex_split_outside_quotes(work, extra, escape_dquote=False))
    if "`" in work:
        ps_unescaped = re.sub(r"`\r?\n", " ", work).replace("`", "")
        parts.extend(_lex_split_outside_quotes(ps_unescaped, extra, escape_dquote=True))
    parts.extend(extra)
    return parts


def _strip_launchers(words):
    """Return (remaining_words, env_split_strings) after skipping VAR=value and launchers."""
    i = 0
    active_launcher = None
    env_splits = []
    while i < len(words):
        w = words[i]
        wl = w.lower()
        if ASSIGNMENT.match(w):
            i += 1
            continue
        if wl in LAUNCHERS:
            active_launcher = wl
            i += 1
            continue
        if active_launcher == "env":
            if w in ("-S", "--split-string"):
                if i + 1 < len(words):
                    env_splits.append(words[i + 1])
                    i += 2
                    continue
                i += 1
                continue
            if w.startswith("--split-string="):
                env_splits.append(_strip_outer_quotes(w.split("=", 1)[1]))
                i += 1
                continue
            if w.startswith("-S") and len(w) > 2:
                env_splits.append(_strip_outer_quotes(w[2:]))
                i += 1
                continue
        if active_launcher and w.startswith("-"):
            if w in LAUNCHER_VALUE_FLAGS.get(active_launcher, ()):
                i += 2
            else:
                i += 1
            continue
        break
    return words[i:], env_splits


def _extract_shell_inner_tokens(raw_rest):
    """Unwrap shell wrapper arguments (cmd /c, powershell -Command, sh -c) into tokens."""
    chunks = []
    for rw in raw_rest:
        cleaned = re.sub(
            r'^(?:-[a-z]*c|--?command=?|(?:\/[a-z]+)*\/[ck])(?=$|["\'])',
            "",
            rw,
            flags=re.IGNORECASE,
        )
        if not cleaned:
            continue
        chunks.append(_strip_outer_quotes(cleaned))
    joined = " ".join(c for c in chunks if c)
    joined = re.sub(r"(&&|\|\||[;|\r\n{}()])", r" \1 ", joined)
    out = []
    for tok in WORD_TOKEN.findall(joined):
        if tok in ("&&", "||", ";", "|", "(", ")", "{", "}"):
            out.append(tok)
            continue
        if tok == "&":
            continue
        cleaned = _strip_outer_quotes(tok.lstrip("&").strip()).strip("\"'")
        if cleaned:
            out.append(cleaned)
    return out


def _match_dangerous_part(raw_words):
    """Return a rule name if one simple command or shell wrapper invokes dangerous git."""
    words, env_splits = _strip_launchers([_strip_outer_quotes(w) for w in raw_words])
    for split_cmd in env_splits:
        hit = match_dangerous_command(split_cmd)
        if hit:
            return hit
    if not words:
        return None
    offset = len(raw_words) - len(words)
    raw_rest = raw_words[offset + 1:]

    base = _cmd_base(words[0])
    rest = words[1:]

    if base in SHELLS and any(SHELL_RUN_FLAG.match(w) for w in rest):
        inner = _extract_shell_inner_tokens(raw_rest)
        segs, cur = [], []
        for tok in inner:
            if tok in ("&&", "||", ";", "|", "(", ")", "{", "}"):
                if cur:
                    segs.append(cur)
                    cur = []
            else:
                cur.append(tok)
        if cur:
            segs.append(cur)
        for seg in segs:
            for i, w in enumerate(seg):
                if _is_git_command(w):
                    hit = _env_skip_hit(seg[:i]) or _check_git(seg[i + 1:])
                    if hit:
                        return hit
        return None

    # Catch bare forms outside git prefix as defense in depth.
    if base == "push" and any(a in ("--force", "-f") or a.startswith("--force-with-lease") for a in rest):
        return "push --force"
    if base == "reset" and any(a in ("--hard", "-hard") for a in rest):
        return "reset --hard"

    if base in ("start-process", "saps"):
        for j, w in enumerate(rest):
            if _is_git_command(w):
                args = [a for x in rest[j + 1:] for a in x.split(",")]
                return _check_git(args)
        return None

    if INLINE_CODE_RUNNERS.match(base):
        return _inline_code_hit(rest)

    if not _is_git_command(words[0]):
        return None
    return _env_skip_hit(raw_words[:offset]) or _check_git(rest)


def match_dangerous_command(command):
    """Return the matched dangerous git rule name for command, or None if safe."""
    if not command or not isinstance(command, str):
        return None
    for part in _extract_command_parts(command):
        if RISKY_ENV_PS.search(part):
            return "hook-skipping env var"
        words = [w for w in WORD_TOKEN.findall(part) if w.strip("\"'")]
        if not words:
            continue
        hit = _match_dangerous_part(words)
        if hit:
            return hit
    return None


def _is_secret_token(raw):
    """Return True when raw names a secret config or environment file."""
    token = raw.strip("\"'` ").replace("`", "").strip()
    if not token:
        return False
    lower = token.lower()
    base = re.split(r"[\\/]", lower)[-1]
    if not base:
        return False
    if lower.endswith((EXT_INI, EXT_ENV)):
        return True
    m = ENV_FILE_RE.match(base)
    return bool(m and m.group(1) not in SAFE_ENV_SUFFIXES)


def _is_self_contained_exclusion(raw_word):
    """Allow safe glob exclusion flags like :!*.ext or --exclude=*.ext."""
    t = _strip_outer_quotes(raw_word.strip())
    val = None
    if t.startswith((":!", ":^")):
        val = t[2:]
    elif m := re.match(r"^:\([a-z,]*exclude[a-z,]*\)(.+)$", t, re.IGNORECASE):
        val = m.group(1)
    elif m := re.match(r"^--exclude=(.+)$", t, re.IGNORECASE):
        val = _strip_outer_quotes(m.group(1))
    elif m := re.match(r"^(?:--i?glob|-g)=(.+)$", t, re.IGNORECASE):
        inner = _strip_outer_quotes(m.group(1))
        if inner.startswith("!"):
            val = inner[1:]
    return bool(val and SAFE_GLOB_VALUE.match(val))


def _check_candidate_piece(piece):
    """Inspect a token and optional key=value / prefix:path suffix for secret filenames."""
    if not piece:
        return None
    if _is_secret_token(piece):
        return piece
    eq_idx = piece.find("=")
    if eq_idx != -1 and _is_secret_token(piece[eq_idx + 1:]):
        return piece
    colon_idx = piece.rfind(":")
    if colon_idx > 1 and _is_secret_token(piece[colon_idx + 1:]):
        return piece
    if colon_idx == 1 and not re.match(r"^[a-zA-Z]:[\\/]", piece) and _is_secret_token(piece[2:]):
        return piece
    return None


def _token_hits_secret(raw):
    """Return the first secret-like comma-delimited piece in raw, or None."""
    for part in raw.split(","):
        hit = _check_candidate_piece(part.strip())
        if hit:
            return hit
    return None


def _strip_pure_git_commit_message(cmd):
    """Strip -m/--message text from a single pure git commit command so prose mentions do not trigger."""
    if "`" in cmd or "$(" in cmd or "<(" in cmd or ">(" in cmd:
        return cmd
    if '\\"' in cmd and len(_lex_split_outside_quotes(cmd, [], escape_dquote=False)) != 1:
        return cmd
    sanitized = LEX_TOKEN.sub(
        lambda m: ""
        if m.group(0).startswith("#")
        else (re.sub(r"[\r\n;&|()<>]", " ", m.group(0)) if m.group(0)[0] in ('"', "'") else m.group(0)),
        cmd,
    )
    if "<" in sanitized or ">" in sanitized:
        return cmd
    parts = [p.strip() for p in re.split(r"&&|\|\||[;&|\r\n()]", sanitized) if p.strip()]
    if len(parts) != 1:
        return cmd

    raw_words = WORD_TOKEN.findall(cmd.strip())
    if not raw_words:
        return cmd
    unq = [w.strip("\"'") for w in raw_words]
    if not _is_git_command(unq[0]):
        return cmd

    i = 1
    while i < len(unq):
        a = unq[i]
        if a in GIT_OPTIONS_WITH_ARG:
            i += 2
            continue
        if a.startswith("-"):
            i += 1
            continue
        break
    if i >= len(unq) or unq[i].lower() != "commit":
        return cmd

    kept = raw_words[:i + 1]
    j = i + 1
    while j < len(raw_words):
        a = unq[j]
        if a == "--":
            kept.extend(raw_words[j:])
            break
        if a in COMMIT_OPTIONS_WITH_ARG:
            kept.append(raw_words[j])
            if j + 1 < len(raw_words):
                kept.append(raw_words[j + 1])
            j += 2
            continue
        if a == "--message" or re.match(r"^-[a-zA-Z]*m$", a):
            j += 2
            continue
        if a.startswith("--message=") or (a.startswith("-m") and len(a) > 2 and not a.startswith("--")):
            j += 1
            continue
        kept.append(raw_words[j])
        j += 1
    return " ".join(kept)


def _collect_comma_list(unquoted, idx, initial_val, target_paths):
    """Append initial_val and any comma-continued path arguments starting at idx."""
    val = initial_val
    target_paths.append(val)
    while idx < len(unquoted) and (val.endswith(",") or unquoted[idx] == "," or unquoted[idx].startswith(",")):
        val = unquoted[idx]
        if val != ",":
            target_paths.append(val.lstrip(","))
        elif idx + 1 < len(unquoted):
            idx += 1
            val = unquoted[idx]
            target_paths.append(val)
        idx += 1
    return idx


def _is_safe_inspect_command(part):
    """Return True when part is a read-only search/listing command that does not target secrets."""
    if "`" in part or "$(" in part or "<" in part or ">(" in part:
        return False
    raw_words = WORD_TOKEN.findall(part.strip())
    if not raw_words:
        return False
    unquoted = [w.strip("\"'").strip() for w in raw_words]
    cmd = _cmd_base(unquoted[0])

    if cmd in ("echo", "write-host", "write-output"):
        return "(" not in part

    if cmd in ("get-childitem", "gci", "dir", "ls"):
        if "(" in part:
            return False
        i = 1
        while i < len(unquoted):
            a = unquoted[i]
            al = a.lower()
            if al == "-exclude":
                i += 2
                continue
            if al.startswith(("-exclude=", "--exclude=")):
                i += 1
                continue
            if not _is_self_contained_exclusion(a) and _token_hits_secret(a):
                return False
            i += 1
        return True

    if cmd in ("where-object", "where", "?"):
        sub_tokens = [s.lower() for w in unquoted for s in re.split(r"[\s()\[\]{}\"'`,;|<>:.]+", w) if s]
        if any(s in PS_FILE_READERS for s in sub_tokens):
            return False
        for idx, tok in enumerate(unquoted):
            frags = [tok] + [s for s in re.split(r"[\s()\[\]{}\"'`,;|<>]+", tok) if s]
            if any(_token_hits_secret(frag) for frag in frags):
                prev = unquoted[idx - 1].lower() if idx > 0 else ""
                if prev not in PS_NEGATIVE_OPS:
                    return False
        return True

    if cmd in ("select-string", "sls"):
        if "(" in part:
            return False
        target_paths, pos_args = [], []
        saw_pattern = False
        i = 1
        while i < len(unquoted):
            a = unquoted[i]
            al = a.lower()
            if al == "-pattern":
                saw_pattern = True
                i += 2
                continue
            if al.startswith(("-pattern:", "-pattern=")):
                saw_pattern = True
                i += 1
                continue
            if al in ("-path", "-literalpath", "-include"):
                if i + 1 < len(unquoted):
                    i = _collect_comma_list(unquoted, i + 2, unquoted[i + 1], target_paths)
                else:
                    i += 2
                continue
            if re.match(r"^-(?:path|literalpath|include)[:=]", al):
                val = re.split(r"[:=]", a, 1)[1]
                i = _collect_comma_list(unquoted, i + 1, val, target_paths)
                continue
            flag_name = re.split(r"[:=]", al, 1)[0]
            if flag_name in SLS_VALUE_FLAGS:
                i += 1 if (":" in al or "=" in al) else 2
                continue
            if a.startswith("-"):
                i += 1
                continue
            pos_args.append(a)
            i += 1
        if not saw_pattern and pos_args:
            pos_args = pos_args[1:]
        target_paths.extend(pos_args)
        return not any(not _is_self_contained_exclusion(p) and _token_hits_secret(p) for p in target_paths)

    if cmd == "rg":
        if "(" in part:
            return False
        target_paths, pos_args = [], []
        saw_pattern, past_dd = False, False
        i = 1
        while i < len(unquoted):
            a = unquoted[i]
            if a == "--":
                past_dd = True
                i += 1
                continue
            if past_dd:
                target_paths.append(a)
                i += 1
                continue
            if (
                a in ("-e", "--regexp")
                or a.startswith(("-e=", "--regexp="))
                or (a.startswith("-") and not a.startswith("--") and re.match(r"^-[a-zA-Z]*e$", a))
                or (a.startswith("-e") and not a.startswith("--") and len(a) > 2)
            ):
                saw_pattern = True
                i += 2 if (a in ("-e", "--regexp") or re.match(r"^-[a-zA-Z]*e$", a)) else 1
                continue
            if a in RG_FILE_VALUE_FLAGS or (a.startswith("-") and not a.startswith("--") and re.match(r"^-[a-zA-Z]*f$", a)):
                if i + 1 < len(unquoted) and _token_hits_secret(unquoted[i + 1]):
                    return False
                i += 2
                continue
            if any(a.startswith(f + "=") for f in ("--file", "--ignore-file", "--pre")):
                if _token_hits_secret(a.split("=", 1)[1]):
                    return False
                i += 1
                continue
            if a.startswith("-f") and not a.startswith("--") and len(a) > 2:
                if _token_hits_secret(a[2:]):
                    return False
                i += 1
                continue
            if a in ("-g", "--glob", "--iglob"):
                val = unquoted[i + 1] if i + 1 < len(unquoted) else ""
                if not (val.startswith("!") and SAFE_GLOB_VALUE.match(val[1:])) and _token_hits_secret(val):
                    return False
                i += 2
                continue
            if a in RG_VALUE_FLAGS:
                i += 2
                continue
            if a.startswith("-"):
                if not _is_self_contained_exclusion(a) and _token_hits_secret(a):
                    return False
                i += 1
                continue
            pos_args.append(a)
            i += 1
        if not saw_pattern and pos_args:
            pos_args = pos_args[1:]
        target_paths.extend(pos_args)
        return not any(not _is_self_contained_exclusion(p) and _token_hits_secret(p) for p in target_paths)

    if cmd == "git":
        i = 1
        while i < len(unquoted):
            a = unquoted[i]
            if a in GIT_OPTIONS_WITH_ARG:
                i += 2
                continue
            if a.startswith("-"):
                i += 1
                continue
            break
        if i >= len(unquoted):
            return False
        sub = unquoted[i].lower()
        if sub == "log" and not any(re.match(r"^(?:-p|-u|-L|--patch|--unified)", a, re.IGNORECASE) for a in unquoted):
            return True
        if sub in ("check-ignore", "status", "ls-files"):
            return True
        if sub == "rm" and "--cached" in unquoted:
            return True
        if sub == "grep":
            pos_args, pathspecs = [], []
            saw_pattern, past_dd = False, False
            j = i + 1
            grep_args = unquoted[j:]
            k = 0
            while k < len(grep_args):
                a = grep_args[k]
                if a == "--":
                    past_dd = True
                    k += 1
                    continue
                if past_dd:
                    pathspecs.append(a)
                    k += 1
                    continue
                if a in ("-f", "--file") or (a.startswith("-") and not a.startswith("--") and re.match(r"^-[a-zA-Z]*f$", a)):
                    if k + 1 < len(grep_args) and _token_hits_secret(grep_args[k + 1]):
                        return False
                    saw_pattern = True
                    k += 2
                    continue
                if a.startswith("-f") and not a.startswith("--") and len(a) > 2:
                    if _token_hits_secret(a[2:]):
                        return False
                    saw_pattern = True
                    k += 1
                    continue
                if a in ("-e", "--and", "--or", "--not"):
                    if a == "-e":
                        saw_pattern = True
                        k += 2
                        continue
                    k += 1
                    continue
                if not a.startswith("-"):
                    pos_args.append(a)
                k += 1
            if pos_args or saw_pattern:
                targets = (pos_args if saw_pattern else pos_args[1:]) + pathspecs
                return not any(not _is_self_contained_exclusion(p) and _token_hits_secret(p) for p in targets)

    if cmd == "findstr":
        has_explicit_pattern = False
        non_flags = []
        i = 1
        while i < len(unquoted):
            a = unquoted[i]
            al = a.lower()
            if re.match(r"^[/-][gf]:", al):
                if _token_hits_secret(a[3:]):
                    return False
                if al[1] == "g":
                    has_explicit_pattern = True
                i += 1
                continue
            if al in ("/g", "/f", "-g", "-f"):
                if i + 1 < len(unquoted) and _token_hits_secret(unquoted[i + 1]):
                    return False
                if al[1] == "g":
                    has_explicit_pattern = True
                i += 2
                continue
            if re.match(r"^[/-]c:", al):
                has_explicit_pattern = True
                i += 1
                continue
            if al in ("/c", "-c"):
                has_explicit_pattern = True
                i += 2
                continue
            if a.startswith(("/", "-")):
                i += 1
                continue
            non_flags.append(a)
            i += 1
        if has_explicit_pattern:
            return len(non_flags) >= 1 and not any(_token_hits_secret(f) for f in non_flags)
        if len(non_flags) >= 2:
            return not any(_token_hits_secret(f) for f in non_flags[1:])

    return False


def _scan_string_for_secret(text, is_command_field):
    """Scan a string (shell command or tool argument) for project secret filenames."""
    effective = _strip_pure_git_commit_message(text) if is_command_field else text
    if is_command_field:
        effective = LEX_TOKEN.sub(lambda m: "" if m.group(0).startswith("#") else m.group(0), effective)
    for part in re.split(r"&&|\|\||[;&|\r\n]", effective):
        if is_command_field and _is_safe_inspect_command(part):
            continue
        words = WORD_TOKEN.findall(part.strip())
        if not words:
            continue
        for raw_word in words:
            if _is_self_contained_exclusion(raw_word):
                continue
            unquoted = raw_word.strip("\"'` ").strip()
            direct = _token_hits_secret(unquoted)
            if direct:
                return direct
            for sub in re.split(r"[\s()\[\]{}\"'`,;|<>]+", unquoted):
                hit = _check_candidate_piece(sub)
                if hit:
                    return hit
    return None


def find_secret_in_command(cmd):
    """Return the matched secret token in shell command cmd, or None."""
    if not cmd or not isinstance(cmd, str):
        return None
    return _scan_string_for_secret(cmd, True)


def _walk_args_for_secret(value, key_name):
    """Recursively scan nested tool arguments for secret tokens."""
    if isinstance(value, str):
        return _scan_string_for_secret(value, key_name in ("CommandLine", "command"))
    if isinstance(value, list):
        for item in value:
            hit = _walk_args_for_secret(item, key_name)
            if hit:
                return hit
        return None
    if isinstance(value, dict):
        for k, v in value.items():
            hit = _walk_args_for_secret(v, k)
            if hit:
                return hit
    return None


def _extract_tool_and_args(payload):
    """Extract (tool_name, args_obj, client_guess) from a Claude or Antigravity payload."""
    if not isinstance(payload, dict):
        return "", {}, "claude"
    if isinstance(payload.get("toolCall"), dict):
        tc = payload["toolCall"]
        return tc.get("name") or "", tc.get("args") if isinstance(tc.get("args"), dict) else {}, "agy"
    args = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else payload
    return payload.get("tool_name") or "", args, "claude"


def find_secret_in_payload(payload):
    """Return the matched secret token anywhere in payload tool arguments, or None."""
    _, args, _ = _extract_tool_and_args(payload)
    return _walk_args_for_secret(args, "")


def check_large_jsonl_read(payload):
    """Return a denial reason if payload reads a >100 KB .jsonl file without a <=100-line range."""
    tool_name, args, _ = _extract_tool_and_args(payload)
    if not isinstance(args, dict):
        return None
    if tool_name and tool_name not in ("read_file", "view_file", "Read"):
        return None

    file_path = args.get("Path") or args.get("AbsolutePath") or args.get("TargetFile") or args.get("file_path") or ""
    if not isinstance(file_path, str) or not file_path.strip().lower().endswith(".jsonl"):
        return None

    try:
        size = os.path.getsize(file_path.strip())
    except OSError:
        return None
    if size <= JSONL_MAX_BYTES:
        return None

    s_raw = args.get("StartLine") if "StartLine" in args else args.get("start_line")
    e_raw = args.get("EndLine") if "EndLine" in args else args.get("end_line")
    limit_raw = args.get("limit")
    try:
        s = int(str(s_raw).strip()) if s_raw is not None and str(s_raw).strip() != "" else None
        e = int(str(e_raw).strip()) if e_raw is not None and str(e_raw).strip() != "" else None
    except (ValueError, TypeError):
        s = e = None

    if s is not None and e is not None and s >= 1 and e >= s and (e - s + 1) <= JSONL_MAX_LINES:
        return None

    try:
        lim = int(str(limit_raw).strip()) if limit_raw is not None and str(limit_raw).strip() != "" else None
    except (ValueError, TypeError):
        lim = None
    if lim is not None and 1 <= lim <= JSONL_MAX_LINES:
        return None

    return (
        f"BLOCKED: '{file_path}' exceeds 100 KB ({size} B). "
        "Read with a StartLine/EndLine (or limit) range of <= 100 lines, or parse with python -X utf8 -I."
    )


def check_payload(payload):
    """Evaluate a PreToolUse payload and return (allowed, reason_or_none)."""
    _, args, _ = _extract_tool_and_args(payload)
    cmd = (args.get("CommandLine") or args.get("command") or "") if isinstance(args, dict) else ""

    if isinstance(cmd, str) and cmd and match_dangerous_command(cmd):
        return False, REASON_GIT

    if find_secret_in_payload(payload):
        return False, REASON_SECRET

    jsonl_reason = check_large_jsonl_read(payload)
    if jsonl_reason:
        return False, jsonl_reason

    return True, None


def format_response(allowed, reason, client):
    """Format the hook JSON response for Claude Code or Antigravity."""
    if client == "agy":
        return {"decision": "allow"} if allowed else {"decision": "deny", "reason": reason}
    if allowed:
        return {}
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def main(argv=None):
    """CLI entrypoint reading PreToolUse JSON from stdin and printing the hook decision."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--client", choices=("agy", "claude"), default=None)
    ns, _ = parser.parse_known_args(argv)

    try:
        raw = sys.stdin.read().lstrip("\ufeff")
        payload = json.loads(raw) if raw and raw.strip() else {}
    except (json.JSONDecodeError, OSError, UnicodeDecodeError, ValueError):
        payload = {}

    _, _, guessed_client = _extract_tool_and_args(payload)
    client = ns.client or guessed_client
    allowed, reason = check_payload(payload)
    print(json.dumps(format_response(allowed, reason, client)))


if __name__ == "__main__":
    main()

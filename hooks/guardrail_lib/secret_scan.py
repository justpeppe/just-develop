"""Project secret scanning and safe inspection CLI whitelist."""

from dataclasses import dataclass
import re
from typing import Any

from guardrail_lib.git_policy import (
    COMMIT_ATTACHED_SHORT,
    COMMIT_VALUE_LONG,
    COMMIT_VALUE_SHORT,
    MAX_WRAPPER_DEPTH,
    parse_git_invocation,
)
from guardrail_lib.shell_tokens import (
    SimpleCommand,
    cmd_base,
    strip_quotes,
    tokenize_commands,
)

EXT_INI = ".ini"
EXT_ENV = ".env"
ENV_FILE_RE = re.compile(r"^\.env(.*)$")
SAFE_ENV_SUFFIXES = (".example", ".sample", ".template", ".dist")
COMMAND_KEYS = frozenset({"CommandLine", "command"})

REASON_SECRET = (
    f"BLOCKED: access to project secret files ({EXT_INI}/{EXT_ENV}) is denied. "
    "Inspect *.example, *.sample, *.template, or *.dist instead."
)

COMMIT_MSG_LONG = frozenset({"--message"})
COMMIT_MSG_SHORT = frozenset("m")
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
    v = strip_quotes(val.strip())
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
    stripped = strip_quotes(val.strip()).lstrip("!")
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
    base, args = cmd_base(cmd.argv[0]), cmd.argv[1:]
    if base in ("where-object", "where", "?"):
        return _is_safe_where_object(cmd.argv)
    if base == "findstr":
        return _is_safe_findstr(args)
    if base == "git":
        inv, _ = parse_git_invocation(args)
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
    if cmd.argv and cmd_base(cmd.argv[0]) == "git":
        inv, _ = parse_git_invocation(cmd.argv[1:])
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


def walk_args_for_secret(value: Any, key_name: str, tool_name: str) -> str | None:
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
            if hit := walk_args_for_secret(item, key_name, tool_name):
                return hit
    elif isinstance(value, dict):
        for k, v in value.items():
            if hit := walk_args_for_secret(v, k, tool_name):
                return hit
    return None

"""Quote-aware shell command tokenizer shared by git and secret checks."""

from dataclasses import dataclass
import re

HEREDOC_RE = re.compile(
    r"<<-?\s*['\"]?(\w+)['\"]?([^\n]*)\n.*?\n\1[ \t]*(?=\n|$)", re.DOTALL
)
PS_HERE_SQ_RE = re.compile(r"@'[ \t]*\r?\n(?:.*?\r?\n)?[ \t]*'@", re.DOTALL)
PS_HERE_DQ_RE = re.compile(r'@"[ \t]*\r?\n(?:(.*?)\r?\n)?[ \t]*"@', re.DOTALL)


@dataclass(frozen=True, slots=True)
class SimpleCommand:
    argv: tuple[str, ...]
    raw_argv: tuple[str, ...]
    redirects_out: tuple[str, ...]
    redirects_in: tuple[str, ...]


def cmd_base(word: str) -> str:
    """Return normalized executable basename without path, backticks, or .exe."""
    base = re.split(r"[\\/]", word)[-1].replace("`", "").lower()
    return re.sub(r"\.exe$", "", base)


def strip_quotes(text: str) -> str:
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
            if m.group(0).startswith("&>"):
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

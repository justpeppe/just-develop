"""Repository-wide hygiene checks exercised by the test suite."""

from __future__ import annotations

import os
import re
import subprocess
import urllib.parse
from pathlib import Path

SKIP_SCAN_PATHS = frozenset({"tests/repo_checks.py"})
BINARY_ASSET_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp", ".pdf")
SECRET_PATTERNS = (
    ("user-home-unix", re.compile(r"(?<![\w.])/(?:Users|home)/[A-Za-z0-9._-]+/")),
    ("user-home-windows", re.compile(r"C:[\\/]Users[\\/][A-Za-z0-9._-]+[\\/]")),
    ("aws-access-key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private-key", re.compile(r"BEGIN [A-Z ]*PRIVATE KEY")),
    ("github-token", re.compile(r"(?:gh[posu]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,})")),
    ("api-key-sk", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("slack-token", re.compile(r"\bxox[abp]-[A-Za-z0-9-]{10,}")),
)
SCHEME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
INLINE_CODE_PATTERN = re.compile(r"(`+)([^\n]*?)\1")


def repo_files(repo_root: Path) -> list[Path]:
    """List regular tracked and untracked non-ignored files, falling back to a walk."""
    root = Path(repo_root)
    try:
        result = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
            ],
            capture_output=True,
            check=False,
        )
    except OSError:
        result = None
    if result is not None and result.returncode == 0:
        candidates = [
            root / name.decode("utf-8", "surrogateescape")
            for name in result.stdout.split(b"\x00")
            if name
        ]
        return [path for path in candidates if path.is_file() and not path.is_symlink()]
    return [
        path
        for path in root.rglob("*")
        if path.is_file() and not path.is_symlink() and ".git" not in path.relative_to(root).parts
    ]


def scan_secrets_and_paths(repo_root: Path) -> list[str]:
    """Search authored repository files for machine paths and credential shapes."""
    root = Path(repo_root)
    resolved_root = root.resolve()
    errors: list[str] = []
    for path in repo_files(root):
        try:
            relative = path.resolve().relative_to(resolved_root).as_posix()
        except (OSError, ValueError):
            continue
        if relative in SKIP_SCAN_PATHS:
            continue
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in data[:8192]:
            continue
        text = data.decode("utf-8", "replace")
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(text):
                errors.append(f"{relative}: matched {label}")
    return errors


def _strip_fences(text: str) -> str:
    """Remove Markdown fenced code blocks while keeping non-code lines."""
    output: list[str] = []
    fence_char = ""
    fence_len = 0
    for line in text.splitlines():
        stripped = line.lstrip(" ")
        leading = len(line) - len(stripped)
        if not fence_char:
            if leading <= 3 and (stripped.startswith("```") or stripped.startswith("~~~")):
                marker = stripped[0]
                count = len(stripped) - len(stripped.lstrip(marker))
                if count >= 3 and (marker != "`" or "`" not in stripped[count:]):
                    fence_char = marker
                    fence_len = count
                    continue
            output.append(line)
        elif (
            leading <= 3
            and stripped.startswith(fence_char * fence_len)
            and not stripped.lstrip(fence_char).strip()
        ):
            fence_char = ""
            fence_len = 0
    return "\n".join(output)


def _strip_markdown_code(text: str) -> str:
    """Strip fenced blocks and inline code spans before scanning links."""
    return INLINE_CODE_PATTERN.sub("", _strip_fences(text))


def _read_balanced_parens(text: str, start: int) -> tuple[str, int] | None:
    """Read a balanced parenthesized link body starting right after '('."""
    depth = 1
    index = start
    while index < len(text):
        char = text[index]
        if char == "\n":
            return None
        if char == "\\" and index + 1 < len(text):
            index += 2
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return text[start:index], index + 1
        index += 1
    return None


def _clean_link_target(raw: str) -> str:
    """Extract the destination URI from raw inline link text."""
    trimmed = raw.strip()
    if trimmed.startswith("<"):
        close = trimmed.find(">")
        if close != -1:
            return trimmed[1:close].strip()
    if not trimmed:
        return ""
    return trimmed.split(None, 1)[0]


def _link_targets(text: str) -> list[str]:
    """Return raw inline Markdown link targets outside code blocks and spans."""
    cleaned = _strip_markdown_code(text)
    targets: list[str] = []
    cursor = 0
    while True:
        marker = cleaned.find("](", cursor)
        if marker == -1:
            break
        if marker > 0 and cleaned[marker - 1] == "\\":
            cursor = marker + 2
            continue
        parsed = _read_balanced_parens(cleaned, marker + 2)
        if parsed is None:
            cursor = marker + 2
            continue
        raw, cursor = parsed
        targets.append(_clean_link_target(raw))
    return targets


def _exact_case_exists(resolved_root: Path, base_dir: Path, relative_target: str) -> bool:
    """Verify target stays inside repo and matches directory entry case on disk."""
    try:
        base_parts = list(base_dir.resolve().relative_to(resolved_root).parts)
    except ValueError:
        return False
    parts = list(base_parts)
    for segment in relative_target.replace("\\", "/").split("/"):
        if not segment or segment == ".":
            continue
        if segment == "..":
            if not parts:
                return False
            parts.pop()
            continue
        parts.append(segment)
    current = resolved_root
    for part in parts:
        if not current.is_dir() or part not in os.listdir(current):
            return False
        current = current / part
    try:
        return current.resolve().is_relative_to(resolved_root)
    except OSError:
        return False


def _is_broken_link(path: Path, resolved_root: Path, target: str) -> bool:
    if not target or target.startswith("#") or SCHEME_PATTERN.match(target):
        return False
    if target.startswith("/"):
        return True
    clean = target.split("#", 1)[0].split("?", 1)[0]
    if not clean:
        return False
    unquoted = urllib.parse.unquote(clean)
    return not _exact_case_exists(resolved_root, path.parent, unquoted)


def check_markdown_links(repo_root: Path) -> list[str]:
    """Verify that every relative Markdown link resolves inside the repository."""
    root = Path(repo_root)
    resolved_root = root.resolve()
    errors: list[str] = []
    for path in repo_files(root):
        if path.suffix.lower() != ".md":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        for target in _link_targets(text):
            if _is_broken_link(path, resolved_root, target):
                errors.append(f"{path}: broken link -> {target}")
    return errors


def check_no_tracked_just(repo_root: Path) -> list[str]:
    """Fail when any path under .just/ is tracked in the Git index."""
    root = Path(repo_root)
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "--cached"],
            capture_output=True,
            check=False,
        )
    except OSError:
        return []
    if result.returncode != 0:
        return []
    errors: list[str] = []
    for raw in result.stdout.split(b"\x00"):
        if not raw:
            continue
        name = raw.decode("utf-8", "surrogateescape")
        if name == ".just" or name.startswith(".just/"):
            errors.append(f"{name}: .just/ files must never be tracked in Git")
    return errors


def check_no_crlf(repo_root: Path) -> list[str]:
    """Fail when any non-binary authored repository file contains CR bytes."""
    root = Path(repo_root)
    resolved_root = root.resolve()
    errors: list[str] = []
    for path in repo_files(root):
        if path.suffix.lower() in BINARY_ASSET_SUFFIXES:
            continue
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if b"\x00" in data[:8192]:
            continue
        if b"\r" in data:
            try:
                label = path.resolve().relative_to(resolved_root).as_posix()
            except ValueError:
                label = str(path)
            errors.append(f"{label}: CR/CRLF line endings are not allowed")
    return errors

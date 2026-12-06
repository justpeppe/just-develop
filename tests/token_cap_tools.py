"""Per-file byte budget checks exercised by the test suite."""

from __future__ import annotations

import subprocess
from pathlib import Path

MAX_BYTES = 20000
EXEMPT_NAMES = frozenset(
    {
        "package-lock.json",
        "pnpm-lock.yaml",
        "yarn.lock",
        "uv.lock",
        "cargo.lock",
        "poetry.lock",
        "bun.lock",
        "composer.lock",
        "gemfile.lock",
        "flake.lock",
        "pipfile.lock",
        "pdm.lock",
    }
)
EXEMPT_SUFFIXES = (
    ".min.js",
    ".min.css",
    ".map",
    ".svg",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".pdf",
)


def is_exempt(path: Path) -> bool:
    """Return True for lockfiles and generated or binary asset suffixes."""
    name = path.name.lower()
    return name in EXEMPT_NAMES or name.endswith(EXEMPT_SUFFIXES)


def is_binary(data: bytes) -> bool:
    """Return True when the first block looks like binary content."""
    return b"\x00" in data[:8192]


def check_bytes(path: Path, data: bytes) -> str | None:
    """Return a failure message when the payload exceeds the budget."""
    if is_exempt(path) or is_binary(data):
        return None
    if len(data) > MAX_BYTES:
        return f"{path}: {len(data)} B exceeds {MAX_BYTES} B"
    return None


def check_file(path: Path) -> str | None:
    """Read a file from disk and check its payload."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        return f"{path}: cannot read ({exc})"
    return check_bytes(path, data)


def git(root: Path, *args: str) -> bytes:
    """Run a git command and return stdout as bytes."""
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(f"git {' '.join(args)} failed: {message}")
    return result.stdout


def split_z(output: bytes) -> list[bytes]:
    """Split NUL-delimited git output into non-empty records."""
    return [record for record in output.split(b"\x00") if record]


def staged_blobs(root: Path) -> tuple[list[tuple[str, str]], list[str]]:
    """Return ``(path, sha)`` stage-0 pairs and errors for unmerged entries."""
    entries: list[tuple[str, str]] = []
    unmerged: set[str] = set()
    for record in split_z(git(root, "ls-files", "-z", "--stage")):
        meta, _, raw_path = record.partition(b"\t")
        fields = meta.split()
        if len(fields) != 3:
            continue
        mode, sha, stage = fields
        if mode == b"160000":
            continue
        relative = raw_path.decode("utf-8", "surrogateescape")
        if stage != b"0":
            unmerged.add(relative)
            continue
        entries.append((relative, sha.decode("ascii")))
    return entries, [f"{path}: unmerged index entry" for path in sorted(unmerged)]


def untracked_paths(root: Path) -> list[str]:
    """Return untracked, non-ignored paths from the working tree."""
    output = git(root, "ls-files", "-z", "--others", "--exclude-standard")
    return [record.decode("utf-8", "surrogateescape") for record in split_z(output)]


def _check_tracked_entry(root: Path, relative: str, sha: str) -> str | None:
    """Check both the staged blob and any unstaged working-tree edits."""
    try:
        data = git(root, "cat-file", "blob", sha)
    except (OSError, RuntimeError) as exc:
        return str(exc)
    problem = check_bytes(Path(relative), data)
    if problem:
        return problem
    disk_path = root / relative
    if disk_path.is_file() and not disk_path.is_symlink():
        return check_file(disk_path)
    return None


def check_git(root: Path) -> list[str]:
    """Check tracked/index blobs, tracked worktree edits, and untracked files."""
    try:
        blobs, errors = staged_blobs(root)
        untracked = untracked_paths(root)
    except (OSError, RuntimeError) as exc:
        return [f"cannot inspect git repository: {exc}"]
    for relative, sha in blobs:
        if is_exempt(Path(relative)):
            continue
        problem = _check_tracked_entry(root, relative, sha)
        if problem:
            errors.append(problem)
    for relative in untracked:
        if is_exempt(Path(relative)):
            continue
        disk_path = root / relative
        if not disk_path.is_file() or disk_path.is_symlink():
            continue
        problem = check_file(disk_path)
        if problem:
            errors.append(problem)
    return errors


def check_files(paths: list[str], root: Path) -> list[str]:
    """Check an explicit list of files, resolved against ``root``."""
    errors: list[str] = []
    for raw in paths:
        path = Path(raw).expanduser()
        if not path.is_absolute():
            path = root / path
        problem = check_file(path)
        if problem:
            errors.append(problem)
    return errors


def token_cap_errors(root: Path, files: list[str] | None = None) -> list[str]:
    """Check explicit files, or all tracked and untracked files under ``root``."""
    resolved = Path(root).expanduser().resolve()
    if files:
        return check_files(files, resolved)
    return check_git(resolved)

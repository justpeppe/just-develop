"""Fail when any staged authored file exceeds 5,000 estimated tokens (20,000 B)."""

import argparse
from pathlib import Path
import subprocess
import sys

MAX_TOKENS = 5000
MAX_BYTES = MAX_TOKENS * 4
LOCKFILES = frozenset(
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
GENERATED_SUFFIXES = (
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


def is_exempt_path(path: Path) -> bool:
    """Return True for lockfiles and generated asset extensions."""
    low = path.name.lower()
    return low in LOCKFILES or low.endswith(GENERATED_SUFFIXES)


def _check_blob(label: str, data: bytes) -> tuple[str, int] | None:
    if b"\x00" in data[:8192] or len(data) <= MAX_BYTES:
        return None
    return label, len(data) // 4


def check_explicit_files(paths: list[Path]) -> tuple[list[tuple[str, int]], list[str]]:
    """Inspect explicit CLI paths, reporting missing/unreadable files as errors."""
    oversized: list[tuple[str, int]] = []
    errors: list[str] = []
    for p in paths:
        if not p.is_file():
            errors.append(f"token-cap: file not found: {p}")
            continue
        if is_exempt_path(p):
            continue
        try:
            data = p.read_bytes()
        except OSError as exc:
            errors.append(f"token-cap: cannot read {p}: {exc}")
            continue
        if hit := _check_blob(str(p), data):
            oversized.append(hit)
    return oversized, errors


def _staged_entries() -> list[tuple[str, str, str]]:
    """Return (mode, sha, path) for staged Added/Copied/Modified/Renamed files."""
    diff = subprocess.run(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z"],
        capture_output=True,
        check=True,
    ).stdout
    names = [
        p.decode("utf-8", errors="surrogateescape") for p in diff.split(b"\x00") if p
    ]
    if not names:
        return []
    stage = subprocess.run(
        ["git", "ls-files", "-z", "--stage", "--", *names],
        capture_output=True,
        check=True,
    ).stdout
    entries: list[tuple[str, str, str]] = []
    for rec in stage.split(b"\x00"):
        if not rec:
            continue
        meta, path_b = rec.split(b"\t", 1)
        mode, sha, _ = meta.decode("ascii").split(" ", 2)
        entries.append((mode, sha, path_b.decode("utf-8", errors="surrogateescape")))
    return entries


def check_staged_blobs() -> list[tuple[str, int]]:
    """Inspect staged regular-file blobs directly from the git index."""
    oversized: list[tuple[str, int]] = []
    for mode, sha, rel in _staged_entries():
        if mode in ("120000", "160000") or is_exempt_path(Path(rel)):
            continue
        size = int(
            subprocess.run(
                ["git", "cat-file", "-s", sha], capture_output=True, check=True
            ).stdout.strip()
        )
        if size <= MAX_BYTES:
            continue
        data = subprocess.run(
            ["git", "cat-file", "blob", sha], capture_output=True, check=True
        ).stdout
        if hit := _check_blob(rel, data):
            oversized.append(hit)
    return oversized


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check 5,000-token staged file cap.")
    parser.add_argument("--files", nargs="+", default=None, help="Files to check.")
    ns = parser.parse_args(argv)
    if ns.files is not None:
        oversized, errors = check_explicit_files([Path(p) for p in ns.files])
        for err in errors:
            print(err, file=sys.stderr)
        if errors:
            return 1
    else:
        try:
            oversized = check_staged_blobs()
        except (subprocess.CalledProcessError, OSError) as exc:
            err_out = getattr(exc, "stderr", None)
            detail = err_out.decode("utf-8", "replace").strip() if err_out else str(exc)
            print(f"token-cap: git check failed: {detail}", file=sys.stderr)
            return 1
    for path, tokens in oversized:
        print(
            f"token-cap: {path} is ~{tokens} tokens (limit {MAX_TOKENS}; "
            f"{MAX_BYTES} B). Split it into domain-named modules.",
            file=sys.stderr,
        )
    return 1 if oversized else 0


if __name__ == "__main__":
    raise SystemExit(main())

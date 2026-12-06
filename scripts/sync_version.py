"""Synchronize one version string across JSON files declared in a config."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_CONFIG = ".version-bump.json"
INDEX_PATTERN = re.compile(r"0|[1-9][0-9]*")


class VersionError(Exception):
    """Raised when configuration or target data cannot be processed."""


def load_json(path: Path) -> object:
    """Read a JSON document, wrapping filesystem and parse failures."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise VersionError(f"cannot read {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise VersionError(f"invalid JSON in {path}: {exc}") from exc


def split_pointer(pointer: str) -> list[str]:
    """Split an RFC 6901 JSON pointer into unescaped reference tokens."""
    if not pointer.startswith("/"):
        raise VersionError(f"invalid JSON pointer: {pointer!r}")
    return [part.replace("~1", "/").replace("~0", "~") for part in pointer[1:].split("/")]


def _parse_index(token: str, length: int) -> int:
    """Validate and return a strict RFC 6901 array index."""
    if not INDEX_PATTERN.fullmatch(token):
        raise VersionError(f"JSON pointer token {token!r} is not an index")
    index = int(token)
    if index >= length:
        raise VersionError(f"JSON pointer index {index} is out of range")
    return index


def _step(container: object, token: str) -> object:
    if isinstance(container, dict):
        if token not in container:
            raise VersionError(f"JSON pointer token {token!r} is missing")
        return container[token]
    if isinstance(container, list):
        return container[_parse_index(token, len(container))]
    raise VersionError(f"JSON pointer token {token!r} cannot be resolved")


def resolve_pointer(document: object, pointer: str) -> object:
    """Return the value addressed by an RFC 6901 pointer inside a document."""
    current = document
    for token in split_pointer(pointer):
        current = _step(current, token)
    return current


def assign_pointer(document: object, pointer: str, value: object) -> None:
    """Write a value through an RFC 6901 pointer, requiring the leaf to exist."""
    tokens = split_pointer(pointer)
    if not tokens:
        raise VersionError("target pointer must not be empty")
    current = document
    for token in tokens[:-1]:
        current = _step(current, token)
    leaf = tokens[-1]
    if isinstance(current, dict):
        if leaf not in current:
            raise VersionError(f"JSON pointer token {leaf!r} is missing")
        current[leaf] = value
        return
    if isinstance(current, list):
        current[_parse_index(leaf, len(current))] = value
        return
    raise VersionError(f"JSON pointer token {leaf!r} cannot be assigned")


def parse_targets(document: object) -> list[tuple[str, str]]:
    """Return ``(file, pointer)`` pairs from the ``targets`` list."""
    if not isinstance(document, dict):
        raise VersionError("config root must be a JSON object")
    targets = document.get("targets", [])
    if not isinstance(targets, list):
        raise VersionError("config 'targets' must be a list")
    parsed: list[tuple[str, str]] = []
    for index, item in enumerate(targets):
        if not isinstance(item, dict):
            raise VersionError(f"target {index} must be an object")
        file_name = item.get("file", item.get("path"))
        pointer = item.get("pointer")
        if not isinstance(file_name, str) or not file_name:
            raise VersionError(f"target {index} needs a non-empty 'file'")
        if not isinstance(pointer, str) or not pointer:
            raise VersionError(f"target {index} needs a non-empty 'pointer'")
        parsed.append((file_name, pointer))
    return parsed


def target_path(root: Path, file_name: str) -> Path:
    """Resolve a target path inside ``root``, rejecting escapes or absolutes."""
    raw = Path(file_name).expanduser()
    if raw.is_absolute():
        raise VersionError(f"target path must be relative: {file_name}")
    resolved_root = root.resolve()
    candidate = (resolved_root / raw).resolve()
    if not candidate.is_relative_to(resolved_root):
        raise VersionError(f"target path escapes repository root: {file_name}")
    return candidate


def dump_json(document: object) -> str:
    """Serialize a document as formatted JSON with a final newline."""
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def atomic_write(path: Path, data: bytes) -> None:
    """Write bytes through a temporary file, preserving permissions and symlinks."""
    target = path.resolve()
    mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else None
    descriptor, temporary = tempfile.mkstemp(
        prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
    )
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        if os.name != "nt" and mode is not None:
            os.chmod(temporary, mode)
        os.replace(temporary, target)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def config_version(document: object) -> str:
    """Return a validated, non-empty version string from the config."""
    if not isinstance(document, dict):
        raise VersionError("config root must be a JSON object")
    version = document.get("version")
    if not isinstance(version, str) or not version:
        raise VersionError("config 'version' must be a non-empty string")
    return version


def _validate_new_version(new_version: str) -> None:
    if not new_version or any(char.isspace() for char in new_version):
        raise VersionError("--sync version must be non-empty without whitespace")


def _rollback(written: list[Path], snapshot: dict[Path, bytes]) -> list[str]:
    errors: list[str] = []
    for path in reversed(written):
        try:
            atomic_write(path, snapshot[path])
        except OSError as exc:
            errors.append(f"{path}: {exc}")
    return errors


def _write_with_rollback(updates: dict[Path, bytes], snapshot: dict[Path, bytes]) -> None:
    written: list[Path] = []
    try:
        for path, data in updates.items():
            atomic_write(path, data)
            written.append(path)
    except BaseException as exc:
        rollback_errors = _rollback(written, snapshot)
        if isinstance(exc, Exception):
            detail = f"sync failed and was rolled back: {exc}"
            if rollback_errors:
                detail += f" (rollback errors: {'; '.join(rollback_errors)})"
            raise VersionError(detail) from exc
        raise


def sync(root: Path, config_path: Path, new_version: str) -> None:
    """Write ``new_version`` into the config and every declared target."""
    _validate_new_version(new_version)
    resolved_config = config_path.resolve()
    document = load_json(resolved_config)
    config_version(document)
    targets = parse_targets(document)
    if not isinstance(document, dict):
        raise VersionError("config root must be a JSON object")
    document["version"] = new_version
    docs: dict[Path, object] = {resolved_config: document}
    for file_name, pointer in targets:
        path = target_path(root, file_name)
        if path not in docs:
            docs[path] = load_json(path)
        assign_pointer(docs[path], pointer, new_version)
    updates = {path: dump_json(doc).encode("utf-8") for path, doc in docs.items()}
    try:
        snapshot = {path: path.read_bytes() for path in updates}
    except OSError as exc:
        raise VersionError(f"cannot snapshot original bytes: {exc}") from exc
    _write_with_rollback(updates, snapshot)


def check(root: Path, config_path: Path, tag_ref: str | None) -> None:
    """Verify targets and an optional annotated tag against the config version."""
    document = load_json(config_path)
    version = config_version(document)
    errors: list[str] = []
    for file_name, pointer in parse_targets(document):
        try:
            path = target_path(root, file_name)
            if not path.is_file():
                errors.append(f"missing target file: {path}")
                continue
            target = load_json(path)
            value = resolve_pointer(target, pointer)
        except VersionError as exc:
            errors.append(str(exc))
            continue
        if value != version:
            errors.append(f"{path} {pointer} is {value!r}, expected {version!r}")
    if tag_ref is not None:
        errors.extend(check_tag(root, tag_ref, version))
    if errors:
        raise VersionError("\n".join(errors))


def check_tag(root: Path, tag_ref: str, version: str) -> list[str]:
    """Require an annotated tag whose name, minus a ``v``, matches the version."""
    if not tag_ref or tag_ref.startswith("-"):
        return [f"invalid tag reference: {tag_ref!r}"]
    full_ref = tag_ref if tag_ref.startswith("refs/tags/") else f"refs/tags/{tag_ref}"
    try:
        fmt = subprocess.run(
            ["git", "check-ref-format", full_ref],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        return [f"cannot run git: {exc}"]
    if fmt.returncode != 0:
        return [f"invalid tag reference: {tag_ref!r}"]
    result = subprocess.run(
        ["git", "-C", str(root), "cat-file", "-t", "--", full_ref],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return [f"tag not found: {tag_ref}"]
    kind = result.stdout.strip()
    if kind != "tag":
        return [f"{tag_ref} is a {kind or 'unknown'} object, not an annotated tag"]
    tag_name = full_ref.removeprefix("refs/tags/")
    if tag_name.removeprefix("v") != version:
        return [f"tag {tag_ref} does not match version {version}"]
    return []


def build_parser() -> argparse.ArgumentParser:
    """Build the command line parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=DEFAULT_CONFIG, help="version config JSON path")
    parser.add_argument("--root", default=None, help="repository root (default: config parent)")
    parser.add_argument("--sync", metavar="VERSION", help="write VERSION to the config and targets")
    parser.add_argument("--check", action="store_true", help="verify targets match the config")
    parser.add_argument("--tag-ref", metavar="TAG", help="verify an annotated tag matches")
    return parser


def _validate_mode(args: argparse.Namespace) -> str | None:
    if args.sync is not None and args.check:
        return "error: --sync and --check are mutually exclusive"
    if args.sync is not None and args.tag_ref is not None:
        return "error: --tag-ref can only be used with --check"
    if args.sync is None and not args.check:
        return "error: one of --sync or --check is required"
    return None


def main(argv: list[str] | None = None) -> int:
    """Run the version tool and return a process exit code."""
    args = build_parser().parse_args(argv)
    error = _validate_mode(args)
    if error:
        print(error, file=sys.stderr)
        return 1
    config_path = Path(args.config).expanduser()
    if not config_path.is_absolute():
        config_path = (Path.cwd() / config_path).resolve()
    root = Path(args.root).expanduser() if args.root else config_path.parent
    if not root.is_absolute():
        root = (Path.cwd() / root).resolve()
    try:
        if args.sync is not None:
            sync(root, config_path, args.sync)
            print(f"synced version {args.sync}")
        else:
            check(root, config_path, args.tag_ref)
            print("version check passed")
    except VersionError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

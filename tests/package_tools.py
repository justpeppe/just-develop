"""Package validation helpers exercised by the test suite."""

from __future__ import annotations

import re
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from manifest_checks import validate_manifests  # noqa: E402
from repo_checks import (  # noqa: E402
    check_markdown_links,
    check_no_crlf,
    check_no_tracked_just,
    scan_secrets_and_paths,
)

REPO_ROOT = TESTS_DIR.parent
ROUTER_PATH = Path("rules") / "AGENTS.md"
ROUTER_MAX_LINES = 40
ROUTER_MAX_BYTES = 1200
AUTO_PREFIX = "Use when "
MANUAL_GUARD = "Run ONLY when explicitly requested by the user; do not auto-invoke."
DESCRIPTION_MAX_BYTES = 250
AUTO_DESCRIPTOR_MAX_BYTES = 1400
NAME_PATTERN = re.compile(r"[a-z0-9-]+")
MULTILINE_MARKERS = frozenset({"|", "|-", "|+", ">", ">-", ">+"})
KEY_PATTERN = re.compile(r"[A-Za-z0-9_.-]+")
QUOTED_ESCAPES = {'"': '"', "\\": "\\", "n": "\n", "t": "\t"}

__all__ = [
    "AUTO_DESCRIPTOR_MAX_BYTES",
    "AUTO_PREFIX",
    "DESCRIPTION_MAX_BYTES",
    "FrontmatterError",
    "MANUAL_GUARD",
    "REPO_ROOT",
    "ROUTER_MAX_BYTES",
    "ROUTER_MAX_LINES",
    "check_markdown_links",
    "check_no_crlf",
    "check_no_tracked_just",
    "parse_frontmatter",
    "scan_secrets_and_paths",
    "validate_gitattributes",
    "validate_manifests",
    "validate_repository",
    "validate_router",
    "validate_skills_dir",
]


class FrontmatterError(ValueError):
    """Raised when SKILL.md frontmatter leaves the closed grammar."""


def _split_document(text: str) -> tuple[list[str], list[str]]:
    """Return frontmatter lines and body lines, rejecting non-canonical input."""
    if text.startswith("\ufeff"):
        raise FrontmatterError("frontmatter must not start with a UTF-8 BOM")
    if "\r" in text:
        raise FrontmatterError("frontmatter must use LF line endings")
    lines = text.split("\n")
    if not lines or lines[0] != "---":
        raise FrontmatterError("missing opening --- delimiter")
    try:
        end = lines.index("---", 1)
    except ValueError as exc:
        raise FrontmatterError("missing closing --- delimiter") from exc
    return lines[1:end], lines[end + 1 :]


def _parse_quoted(key: str, raw: str, number: int) -> str:
    """Parse a double-quoted scalar that may not carry trailing text."""
    output: list[str] = []
    index = 1
    while index < len(raw):
        char = raw[index]
        if char == "\\":
            if index + 1 >= len(raw):
                raise FrontmatterError(f"line {number}: dangling escape in {key!r}")
            nxt = raw[index + 1]
            output.append(QUOTED_ESCAPES.get(nxt, "\\" + nxt))
            index += 2
            continue
        if char == '"':
            if raw[index + 1 :].strip():
                raise FrontmatterError(f"line {number}: text after closing quote in {key!r}")
            return "".join(output)
        output.append(char)
        index += 1
    raise FrontmatterError(f"line {number}: unterminated quoted value for {key!r}")


def _parse_scalar(key: str, raw: str, number: int) -> str | bool:
    """Parse one closed-grammar YAML value."""
    if raw in MULTILINE_MARKERS:
        raise FrontmatterError(f"line {number}: multiline scalars are not allowed")
    if not raw:
        raise FrontmatterError(f"line {number}: missing value for {key!r}")
    if raw.startswith('"'):
        return _parse_quoted(key, raw, number)
    if key == "description":
        raise FrontmatterError(f"line {number}: description must be double-quoted")
    if raw in ("true", "false"):
        return raw == "true"
    if "#" in raw:
        raise FrontmatterError(f"line {number}: comments are not allowed")
    if ": " in raw:
        raise FrontmatterError(f"line {number}: unquoted ':' is not allowed")
    return raw


def parse_frontmatter(text: str) -> dict[str, str | bool]:
    """Parse strict, closed-grammar frontmatter into a mapping."""
    meta_lines, _ = _split_document(text)
    meta: dict[str, str | bool] = {}
    for number, line in enumerate(meta_lines, start=2):
        if not line:
            raise FrontmatterError(f"line {number}: blank line inside frontmatter")
        if line[0] in " \t":
            raise FrontmatterError(f"line {number}: nested indentation is not allowed")
        if line.startswith("- "):
            raise FrontmatterError(f"line {number}: list items are not allowed")
        key, separator, raw = line.partition(":")
        if not separator or not key:
            raise FrontmatterError(f"line {number}: expected 'key: value'")
        if not KEY_PATTERN.fullmatch(key):
            raise FrontmatterError(f"line {number}: invalid key {key!r}")
        if key in meta:
            raise FrontmatterError(f"line {number}: duplicate key {key!r}")
        meta[key] = _parse_scalar(key, raw.strip(), number)
    return meta


def _is_manual(meta: dict[str, str | bool]) -> bool:
    """Return True when a skill opts out of model invocation."""
    value = meta.get("disable-model-invocation")
    return value is True or value == "true"


def _first_body_line(text: str) -> str:
    """Return the first body line, skipping a single optional title heading."""
    _, body = _split_document(text)
    skipped_title = False
    for line in body:
        stripped = line.strip()
        if not stripped:
            continue
        if not skipped_title and stripped.startswith("# "):
            skipped_title = True
            continue
        return stripped
    return ""


def _section(lines: list[str], key: str) -> list[str] | None:
    """Return lines nested under a top-level (indent-0) YAML key."""
    prefix = f"{key}:"
    for index, line in enumerate(lines):
        if not line.startswith(prefix):
            continue
        rest = line[len(prefix) :].strip()
        if rest and not rest.startswith("#"):
            continue
        nested: list[str] = []
        for following in lines[index + 1 :]:
            if len(following) - len(following.lstrip()) == 0:
                break
            nested.append(following)
        return nested
    return None


def _clean_quoted_yaml(val: str) -> str | None:
    """Unwrap a single- or double-quoted YAML scalar, allowing trailing # comment."""
    quote = val[0]
    out: list[str] = []
    index = 1
    while index < len(val):
        char = val[index]
        if quote == '"' and char == "\\" and index + 1 < len(val):
            nxt = val[index + 1]
            out.append(QUOTED_ESCAPES.get(nxt, nxt))
            index += 2
            continue
        if quote == "'" and char == "'" and index + 1 < len(val) and val[index + 1] == "'":
            out.append("'")
            index += 2
            continue
        if char == quote:
            rest = val[index + 1 :].strip()
            if rest and not rest.startswith("#"):
                return None
            return "".join(out)
        out.append(char)
        index += 1
    return None


def _clean_yaml_scalar(raw: str) -> str | None:
    """Normalize a YAML child scalar, stripping inline comments and outer quotes."""
    val = raw.strip()
    if not val or val.startswith("#"):
        return ""
    if val[0] in ('"', "'"):
        return _clean_quoted_yaml(val)
    return val.split("#", 1)[0].strip()


def _section_values(lines: list[str]) -> tuple[dict[str, str], list[str]]:
    """Parse direct child key/value entries of one top-level YAML block."""
    if not lines:
        return {}, []
    child_indent = len(lines[0]) - len(lines[0].lstrip())
    values: dict[str, str] = {}
    errors: list[str] = []
    for line in lines:
        indent = len(line) - len(line.lstrip())
        if indent != child_indent:
            continue
        key, separator, raw = line.strip().partition(":")
        if not separator or not key:
            errors.append(f"invalid entry {line.strip()!r}")
            continue
        if key in values:
            errors.append(f"duplicate key {key!r}")
            continue
        cleaned = _clean_yaml_scalar(raw)
        if cleaned is None:
            errors.append(f"malformed value for {key!r}")
        elif not cleaned:
            errors.append(f"empty value for {key!r}")
        else:
            values[key] = cleaned
    return values, errors


def _validate_openai_yaml(skill_dir: Path, manual: bool) -> list[str]:
    """Validate the synced Codex adapter for one skill."""
    path = skill_dir / "agents" / "openai.yaml"
    if not path.is_file():
        return [f"{skill_dir}: missing agents/openai.yaml"]
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{path}: cannot read ({exc})"]
    lines = [
        line.rstrip()
        for line in text.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    errors: list[str] = []
    interface = _section(lines, "interface")
    if interface is None:
        errors.append(f"{path}: missing interface block")
    else:
        names, parse_errors = _section_values(interface)
        errors.extend(f"{path}: {err}" for err in parse_errors)
        for required in ("display_name", "short_description"):
            if not names.get(required):
                errors.append(f"{path}: interface.{required} is required")
    policy = _section(lines, "policy")
    policy_values: dict[str, str] = {}
    if policy is not None:
        policy_values, policy_errors = _section_values(policy)
        errors.extend(f"{path}: {err}" for err in policy_errors)
    value = policy_values.get("allow_implicit_invocation")
    if manual and value != "false":
        errors.append(f"{path}: policy.allow_implicit_invocation must be false for Manual skills")
    if not manual and value is not None:
        errors.append(f"{path}: policy.allow_implicit_invocation must be absent for Auto skills")
    return errors


def _validate_layout(skill_dir: Path, text: str) -> list[str]:
    """Reject skill-local scripts and orphan reference documents."""
    errors: list[str] = []
    for folder in skill_dir.rglob("scripts"):
        if folder.is_dir():
            errors.append(f"{folder}: scripts/ folders are not allowed inside skills")
    references = skill_dir / "references"
    if references.is_dir():
        for reference in sorted(references.glob("*.md")):
            relative = reference.relative_to(skill_dir).as_posix()
            if relative not in text and reference.name not in text:
                errors.append(f"{reference}: orphan reference not cited in SKILL.md")
    return errors


def _validate_name(skill_file: Path, name: object, folder: str) -> list[str]:
    """Validate the skill name against the folder and naming rules."""
    if not isinstance(name, str) or not NAME_PATTERN.fullmatch(name):
        return [f"{skill_file}: name must match ^[a-z0-9-]+$"]
    if len(name) > 64:
        return [f"{skill_file}: name exceeds 64 characters"]
    if name != folder:
        return [f"{skill_file}: name {name!r} must equal folder {folder!r}"]
    return []


def _validate_description(skill_file: Path, text: str, description: str, manual: bool) -> list[str]:
    """Validate description budget and the Auto versus Manual prefix rule."""
    errors: list[str] = []
    if len(description.encode("utf-8")) > DESCRIPTION_MAX_BYTES:
        errors.append(f"{skill_file}: description exceeds {DESCRIPTION_MAX_BYTES} B")
    if manual:
        if description.startswith(AUTO_PREFIX):
            errors.append(f"{skill_file}: Manual description must not start with {AUTO_PREFIX!r}")
        if MANUAL_GUARD not in _first_body_line(text):
            errors.append(f"{skill_file}: Manual body must contain the portability guard")
    elif not description.startswith(AUTO_PREFIX):
        errors.append(f"{skill_file}: Auto description must start with {AUTO_PREFIX!r}")
    return errors


def _skill_errors(skill_dir: Path) -> tuple[list[str], int]:
    """Return errors for one skill and its Auto descriptor byte weight."""
    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        return [f"{skill_dir}: missing SKILL.md"], 0
    try:
        text = skill_file.read_text(encoding="utf-8")
        meta = parse_frontmatter(text)
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{skill_file}: cannot read ({exc})"], 0
    except FrontmatterError as exc:
        return [f"{skill_file}: {exc}"], 0
    name = meta.get("name")
    description = meta.get("description")
    errors = _validate_name(skill_file, name, skill_dir.name)
    if not isinstance(description, str):
        errors.append(f"{skill_file}: description must be a string")
        return errors, 0
    manual = _is_manual(meta)
    errors.extend(_validate_description(skill_file, text, description, manual))
    auto_size = 0
    if not manual and isinstance(name, str):
        auto_size = len((name + description).encode("utf-8"))
    errors.extend(_validate_openai_yaml(skill_dir, manual))
    errors.extend(_validate_layout(skill_dir, text))
    return errors, auto_size


def validate_skills_dir(skills_dir: Path) -> list[str]:
    """Validate every skill folder, its adapter, and the Auto descriptor budget."""
    skills_dir = Path(skills_dir)
    if not skills_dir.is_dir():
        return [f"{skills_dir}: skills directory is missing"]
    errors: list[str] = []
    auto_bytes = 0
    for skill_dir in sorted(path for path in skills_dir.iterdir() if path.is_dir()):
        if skill_dir.name.startswith("."):
            continue
        skill_errors, auto_size = _skill_errors(skill_dir)
        errors.extend(skill_errors)
        auto_bytes += auto_size
    if auto_bytes > AUTO_DESCRIPTOR_MAX_BYTES:
        errors.append(
            f"{skills_dir}: Auto descriptor sum {auto_bytes} B exceeds "
            f"{AUTO_DESCRIPTOR_MAX_BYTES} B"
        )
    return errors


def validate_router(repo_root: Path) -> list[str]:
    """Validate the shipped router file's existence, endings, and size."""
    path = Path(repo_root) / ROUTER_PATH
    if not path.is_file():
        return [f"{path}: router file is missing"]
    data = path.read_bytes()
    errors: list[str] = []
    if b"\r" in data:
        errors.append(f"{path}: CR/CRLF line endings are not allowed")
    if any(byte < 0x20 and byte not in (0x09, 0x0A) for byte in data):
        errors.append(f"{path}: control characters are not allowed")
    try:
        lines = data.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        return [f"{path}: router must be valid UTF-8"]
    if len(lines) > ROUTER_MAX_LINES:
        errors.append(f"{path}: {len(lines)} lines exceeds {ROUTER_MAX_LINES}")
    if len(data) > ROUTER_MAX_BYTES:
        errors.append(f"{path}: {len(data)} B exceeds {ROUTER_MAX_BYTES} B")
    return errors


def validate_gitattributes(repo_root: Path) -> list[str]:
    """Require at least one non-comment LF normalization rule."""
    path = Path(repo_root) / ".gitattributes"
    if not path.is_file():
        return [f"{path}: missing .gitattributes"]
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"{path}: cannot read ({exc})"]
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped and not stripped.startswith("#") and "eol=lf" in stripped:
            return []
    return [f"{path}: must contain a non-comment eol=lf rule"]


def validate_repository(
    repo_root: Path, require_skills: bool = False, require_manifests: bool = False
) -> list[str]:
    """Run every package check against a repository root."""
    root = Path(repo_root)
    errors: list[str] = []
    errors.extend(validate_router(root))
    errors.extend(scan_secrets_and_paths(root))
    errors.extend(check_markdown_links(root))
    if (root / ".claude-plugin").is_dir() or require_manifests:
        errors.extend(validate_manifests(root))
    skills_dir = root / "skills"
    if skills_dir.is_dir() or require_skills:
        errors.extend(validate_skills_dir(skills_dir))
    errors.extend(validate_gitattributes(root))
    errors.extend(check_no_tracked_just(root))
    errors.extend(check_no_crlf(root))
    return errors

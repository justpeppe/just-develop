"""Manifest and hook-schema validation helpers exercised by the test suite."""

from __future__ import annotations

import json
from pathlib import Path

EXPECTED_HOOK_COMMAND = '"${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.cmd" session-start'


def _load_json_dict(root: Path, relative: str, errors: list[str]) -> dict[str, object] | None:
    path = root / relative
    if not path.is_file():
        errors.append(f"{relative}: missing manifest file")
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(f"{relative}: invalid JSON ({exc})")
        return None
    if not isinstance(data, dict):
        errors.append(f"{relative}: root must be a JSON object")
        return None
    return data


def _require_strings(
    doc: dict[str, object], label: str, keys: tuple[str, ...], errors: list[str]
) -> None:
    for key in keys:
        value = doc.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{label}: {key} must be a non-empty string")


def _require_dict(
    doc: dict[str, object], label: str, key: str, errors: list[str]
) -> dict[str, object] | None:
    value = doc.get(key)
    if not isinstance(value, dict):
        errors.append(f"{label}: {key} must be an object")
        return None
    return value


def _check_claude_plugin(root: Path, errors: list[str]) -> None:
    label = ".claude-plugin/plugin.json"
    doc = _load_json_dict(root, label, errors)
    if doc is None:
        return
    _require_strings(
        doc, label, ("name", "version", "description", "license", "repository"), errors
    )
    author = _require_dict(doc, label, "author", errors)
    if author is not None:
        _require_strings(author, f"{label}:author", ("name", "url"), errors)
    _check_asset_path(root, label, "logo", doc.get("logo"), errors)
    if doc.get("hooks") != "./hooks/claude-hooks.json":
        errors.append(f"{label}: hooks must equal './hooks/claude-hooks.json'")
    if "skills" in doc:
        errors.append(f"{label}: 'skills' array must be omitted for flat discovery")


def _check_claude_marketplace(root: Path, errors: list[str]) -> None:
    label = ".claude-plugin/marketplace.json"
    doc = _load_json_dict(root, label, errors)
    if doc is None:
        return
    _require_strings(doc, label, ("name",), errors)
    owner = _require_dict(doc, label, "owner", errors)
    if owner is not None:
        _require_strings(owner, f"{label}:owner", ("name", "email"), errors)
    metadata = _require_dict(doc, label, "metadata", errors)
    if metadata is not None:
        _require_strings(metadata, f"{label}:metadata", ("description", "version"), errors)
    plugins = doc.get("plugins")
    if not isinstance(plugins, list) or not plugins or not isinstance(plugins[0], dict):
        errors.append(f"{label}: plugins must be a non-empty object array")
        return
    entry = plugins[0]
    _require_strings(entry, f"{label}:plugins[0]", ("name", "version", "description"), errors)
    if entry.get("source") != "./":
        errors.append(f"{label}: plugins[0].source must equal './'")


def _check_asset_path(root: Path, label: str, key: str, value: object, errors: list[str]) -> None:
    if value is None:
        return
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{label}: {key} must be a non-empty string")
        return
    resolved = (root / value).resolve()
    try:
        inside = resolved.is_relative_to(root.resolve())
    except OSError:
        inside = False
    if not inside or not resolved.is_file():
        errors.append(f"{label}: missing asset target for {key}: {value}")


def _check_codex_plugin(root: Path, errors: list[str]) -> None:
    label = ".codex-plugin/plugin.json"
    doc = _load_json_dict(root, label, errors)
    if doc is None:
        return
    _require_strings(doc, label, ("name", "version", "description"), errors)
    author = doc.get("author")
    if isinstance(author, dict):
        _require_strings(author, f"{label}:author", ("name",), errors)
    elif not isinstance(author, str) or not author.strip():
        errors.append(f"{label}: author is required")
    if doc.get("skills") != "./skills/":
        errors.append(f"{label}: skills must equal './skills/'")
    if doc.get("hooks") != {}:
        errors.append(f"{label}: hooks must equal {{}}")
    iface = _require_dict(doc, label, "interface", errors)
    if iface is not None:
        _require_strings(
            iface, f"{label}:interface", ("displayName", "shortDescription", "category"), errors
        )
        caps = iface.get("capabilities")
        if not isinstance(caps, list) or not caps:
            errors.append(f"{label}: interface.capabilities must be a non-empty array")
        _check_asset_path(root, label, "interface.composerIcon", iface.get("composerIcon"), errors)
        _check_asset_path(root, label, "interface.logo", iface.get("logo"), errors)


def _check_agents_marketplace(root: Path, errors: list[str]) -> None:
    label = ".agents/plugins/marketplace.json"
    doc = _load_json_dict(root, label, errors)
    if doc is None:
        return
    _require_strings(doc, label, ("name",), errors)
    iface = _require_dict(doc, label, "interface", errors)
    if iface is not None:
        _require_strings(iface, f"{label}:interface", ("displayName",), errors)
    plugins = doc.get("plugins")
    if not isinstance(plugins, list) or not plugins or not isinstance(plugins[0], dict):
        errors.append(f"{label}: plugins must be a non-empty object array")
        return
    entry = plugins[0]
    _require_strings(entry, f"{label}:plugins[0]", ("name", "version"), errors)
    if entry.get("source") != {"source": "local", "path": "./"}:
        errors.append(f"{label}: plugins[0].source must be local './'")


def _check_antigravity_plugin(root: Path, errors: list[str]) -> None:
    label = ".antigravity-plugin/plugin.json"
    doc = _load_json_dict(root, label, errors)
    if doc is None:
        return
    _require_strings(
        doc,
        label,
        ("name", "displayName", "version", "description", "category", "repository", "license"),
        errors,
    )
    author = _require_dict(doc, label, "author", errors)
    if author is not None:
        _require_strings(author, f"{label}:author", ("name", "url"), errors)
    _check_asset_path(root, label, "logo", doc.get("logo"), errors)


def _check_gemini_extension(root: Path, errors: list[str]) -> None:
    label = "gemini-extension.json"
    doc = _load_json_dict(root, label, errors)
    if doc is None:
        return
    _require_strings(doc, label, ("name", "version", "description", "contextFileName"), errors)
    context_file = doc.get("contextFileName")
    if context_file != "rules/AGENTS.md":
        errors.append(f"{label}: contextFileName must equal 'rules/AGENTS.md'")
    elif not (root / context_file).is_file():
        errors.append(f"{label}: missing contextFileName target {context_file}")


def _check_session_hook_command(items: object, errors: list[str]) -> None:
    if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
        errors.append("hooks/claude-hooks.json: SessionStart.hooks must be a 1-item array")
        return
    hook = items[0]
    if hook.get("type") != "command":
        errors.append("hooks/claude-hooks.json: SessionStart hook type must be 'command'")
    if hook.get("command") != EXPECTED_HOOK_COMMAND:
        errors.append(f"hooks/claude-hooks.json: command must equal {EXPECTED_HOOK_COMMAND!r}")


def _check_claude_hooks(root: Path, errors: list[str]) -> None:
    doc = _load_json_dict(root, "hooks/claude-hooks.json", errors)
    if doc is None:
        return
    hooks = _require_dict(doc, "hooks/claude-hooks.json", "hooks", errors)
    if hooks is None:
        return
    if set(hooks.keys()) != {"SessionStart"}:
        errors.append("hooks/claude-hooks.json: hooks must declare only SessionStart")
        return
    entries = hooks.get("SessionStart")
    if not isinstance(entries, list) or len(entries) != 1 or not isinstance(entries[0], dict):
        errors.append("hooks/claude-hooks.json: SessionStart must be a 1-item array")
        return
    entry = entries[0]
    if entry.get("matcher") != "startup|clear|compact":
        errors.append("hooks/claude-hooks.json: matcher must be 'startup|clear|compact'")
    _check_session_hook_command(entry.get("hooks"), errors)
    for script in ("hooks/run-hook.cmd", "hooks/session-start"):
        if not (root / script).is_file():
            errors.append(f"{script}: missing hook script")


def validate_manifests(repo_root: Path) -> list[str]:
    """Validate all six client manifests, hooks config, and isolation invariants."""
    root = Path(repo_root)
    errors: list[str] = []
    for forbidden, reason in (
        ("hooks.json", "use hooks/claude-hooks.json instead"),
        ("hooks/hooks.json", "prevents Antigravity double-loading"),
        ("CLAUDE.md", "fails claude plugin validate --strict; keep AGENTS.md"),
    ):
        if (root / forbidden).exists():
            errors.append(f"{forbidden}: forbidden file ({reason})")
    _check_claude_plugin(root, errors)
    _check_claude_marketplace(root, errors)
    _check_codex_plugin(root, errors)
    _check_agents_marketplace(root, errors)
    _check_antigravity_plugin(root, errors)
    _check_gemini_extension(root, errors)
    _check_claude_hooks(root, errors)
    return errors

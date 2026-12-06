"""Tests for tests/manifest_checks.py, including negative schema fixtures."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

import manifest_checks as mc  # noqa: E402
import package_tools as vp  # noqa: E402


def copy_valid_layout(target: Path) -> None:
    """Copy Wave 1 manifests, hooks, and router into a temporary repository."""
    for relative in (
        ".claude-plugin/plugin.json",
        ".claude-plugin/marketplace.json",
        ".codex-plugin/plugin.json",
        ".agents/plugins/marketplace.json",
        ".antigravity-plugin/plugin.json",
        "gemini-extension.json",
        "hooks/claude-hooks.json",
        "hooks/run-hook.cmd",
        "hooks/session-start",
        "rules/AGENTS.md",
        "assets/logo.svg",
        "assets/icon.png",
    ):
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO_ROOT / relative, dest)


def edit_json(path: Path, update: dict[str, object]) -> None:
    """Load, merge/mutate keys in a JSON file, and write back."""
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(update)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


class ManifestValidationTests(unittest.TestCase):
    """Verify Wave 1 manifests, hook wiring, and negative schema rejections."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        copy_valid_layout(self.root)

    def test_live_repository_passes(self) -> None:
        self.assertEqual(mc.validate_manifests(REPO_ROOT), [])
        self.assertEqual(vp.validate_repository(REPO_ROOT, require_manifests=True), [])

    def test_valid_copied_layout_passes(self) -> None:
        self.assertEqual(mc.validate_manifests(self.root), [])

    def test_forbidden_root_files_are_rejected(self) -> None:
        for forbidden in ("hooks.json", "hooks/hooks.json", "CLAUDE.md"):
            target = self.root / forbidden
            target.write_text("{}\n", encoding="utf-8")
            errors = mc.validate_manifests(self.root)
            self.assertTrue(any(forbidden in error for error in errors), forbidden)
            target.unlink()

    def test_claude_plugin_rejects_skills_array_and_wrong_hooks(self) -> None:
        path = self.root / ".claude-plugin" / "plugin.json"
        edit_json(path, {"skills": ["./skills/"]})
        self.assertTrue(any("skills" in e for e in mc.validate_manifests(self.root)))
        copy_valid_layout(self.root)
        edit_json(path, {"hooks": "./hooks.json"})
        self.assertTrue(any("claude-hooks.json" in e for e in mc.validate_manifests(self.root)))

    def test_codex_plugin_rejects_non_empty_hooks(self) -> None:
        edit_json(self.root / ".codex-plugin" / "plugin.json", {"hooks": {"SessionStart": []}})
        self.assertTrue(any("hooks must equal" in e for e in mc.validate_manifests(self.root)))

    def test_claude_hooks_rejects_pretooluse_and_bad_matcher(self) -> None:
        path = self.root / "hooks" / "claude-hooks.json"
        edit_json(path, {"hooks": {"SessionStart": [], "PreToolUse": []}})
        self.assertTrue(any("only SessionStart" in e for e in mc.validate_manifests(self.root)))
        path.write_text(
            json.dumps(
                {
                    "hooks": {
                        "SessionStart": [
                            {
                                "matcher": "startup|resume",
                                "hooks": [{"type": "command", "command": mc.EXPECTED_HOOK_COMMAND}],
                            }
                        ]
                    }
                }
            )
            + "\n",
            encoding="utf-8",
        )
        self.assertTrue(any("startup|clear|compact" in e for e in mc.validate_manifests(self.root)))

    def test_missing_marketplace_and_adapter_fields_are_rejected(self) -> None:
        edit_json(self.root / ".claude-plugin" / "marketplace.json", {"owner": {"name": "a"}})
        self.assertTrue(any("owner" in e for e in mc.validate_manifests(self.root)))
        copy_valid_layout(self.root)
        edit_json(self.root / ".agents" / "plugins" / "marketplace.json", {"plugins": []})
        self.assertTrue(any("plugins" in e for e in mc.validate_manifests(self.root)))
        copy_valid_layout(self.root)
        edit_json(self.root / ".antigravity-plugin" / "plugin.json", {"displayName": ""})
        self.assertTrue(any("displayName" in e for e in mc.validate_manifests(self.root)))
        copy_valid_layout(self.root)
        edit_json(self.root / "gemini-extension.json", {"contextFileName": "GEMINI.md"})
        self.assertTrue(any("contextFileName" in e for e in mc.validate_manifests(self.root)))

    def test_missing_gemini_context_target_is_rejected(self) -> None:
        (self.root / "rules" / "AGENTS.md").unlink()
        self.assertTrue(
            any("missing contextFileName" in e for e in mc.validate_manifests(self.root))
        )

    def test_missing_manifest_asset_target_is_rejected(self) -> None:
        (self.root / "assets" / "icon.png").unlink()
        self.assertTrue(any("interface.logo" in e for e in mc.validate_manifests(self.root)))
        copy_valid_layout(self.root)
        edit_json(self.root / ".antigravity-plugin" / "plugin.json", {"logo": "assets/missing.svg"})
        self.assertTrue(any("logo" in e for e in mc.validate_manifests(self.root)))


if __name__ == "__main__":
    unittest.main()

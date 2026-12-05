"""Package manifest, hook schema, and skill frontmatter tests."""

import json
import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MAX_DESC_BYTES = 250
SKILL_NAME_RE = re.compile(r"^[a-z0-9-]+$")
CODEX_SHORT_DESC_MAX = 30

MANIFESTS = (
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    ".codex-plugin/plugin.json",
    ".antigravity-plugin/plugin.json",
)

REQUIRED_FILES = (
    "SOURCES.md",
    "docs/standards.md",
    "rules/AGENTS.md",
    "examples/personal-config/README.md",
    "hooks.json",
    "hooks/hooks.json",
    "hooks/hooks-codex.json",
)


def parse_frontmatter(text: str) -> dict[str, str] | None:
    """Extract flat key-value YAML frontmatter, rejecting multiline/nested blocks."""
    m = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n|$)", text, re.DOTALL)
    if not m:
        return None
    fields: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0].isspace() or line.lstrip().startswith("- ") or ":" not in line:
            return None
        key, val = line.split(":", 1)
        k = key.strip()
        v = val.strip()
        if not k or k in fields or v in ("|", "|-", ">", ">-"):
            return None
        if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
            v = v[1:-1]
        fields[k] = v
    return fields


class TestPackage(unittest.TestCase):
    """Verify plugin manifests, required docs, hooks configs, and skill frontmatter."""

    def test_manifests_and_versions(self) -> None:
        pkg = json.loads((REPO_ROOT / "package.json").read_text(encoding="utf-8"))
        pkg_version = pkg.get("version")
        self.assertTrue(pkg_version)

        for rel in MANIFESTS:
            with self.subTest(manifest=rel):
                path = REPO_ROOT / rel
                self.assertTrue(path.is_file(), f"missing manifest {rel}")
                data = json.loads(path.read_text(encoding="utf-8"))
                self.assertTrue(data.get("name"), f"missing name in {rel}")
                if "version" in data:
                    self.assertEqual(data["version"], pkg_version, f"{rel} version")

        market = json.loads(
            (REPO_ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")
        )
        self.assertTrue(market.get("description"))
        for entry in market.get("plugins", []):
            self.assertEqual(entry.get("version"), pkg_version)

        codex = json.loads(
            (REPO_ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8")
        )
        short_desc = codex.get("interface", {}).get("shortDescription", "")
        self.assertTrue(0 < len(short_desc) <= CODEX_SHORT_DESC_MAX)
        hooks_ref = codex.get("hooks", "")
        self.assertIsInstance(hooks_ref, str)
        self.assertTrue((REPO_ROOT / hooks_ref.lstrip("./")).is_file())

    def test_required_files_exist(self) -> None:
        for rel in REQUIRED_FILES:
            with self.subTest(file=rel):
                self.assertTrue((REPO_ROOT / rel).is_file(), f"missing {rel}")

    def test_hooks_configs_valid(self) -> None:
        agy = json.loads((REPO_ROOT / "hooks.json").read_text(encoding="utf-8"))
        self.assertIn("PreToolUse", agy.get("just-develop-guardrail", {}))
        for rel in ("hooks/hooks.json", "hooks/hooks-codex.json"):
            with self.subTest(hooks=rel):
                data = json.loads((REPO_ROOT / rel).read_text(encoding="utf-8"))
                self.assertIn("PreToolUse", data.get("hooks", {}))

    def test_skill_frontmatter(self) -> None:
        skill_paths = sorted((REPO_ROOT / "skills").glob("*/SKILL.md"))
        self.assertTrue(skill_paths, "no skills/*/SKILL.md files found")
        for skill_path in skill_paths:
            folder = skill_path.parent.name
            with self.subTest(skill=folder):
                fm = parse_frontmatter(skill_path.read_text(encoding="utf-8"))
                self.assertIsNotNone(fm, f"invalid frontmatter in {folder}")
                name = fm.get("name", "")
                self.assertRegex(name, SKILL_NAME_RE)
                self.assertLessEqual(len(name), 64)
                self.assertEqual(name, folder)
                desc = fm.get("description", "")
                self.assertTrue(desc, f"empty description in {folder}")
                self.assertLessEqual(len(desc.encode("utf-8")), MAX_DESC_BYTES)


if __name__ == "__main__":
    unittest.main()

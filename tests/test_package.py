"""Package manifest, skill frontmatter, and required file tests."""

import glob
import json
import os
import re
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_DESC_BYTES = 250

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
)


def parse_frontmatter(text):
    """Extract key-value pairs from a leading YAML frontmatter block."""
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
    if not m:
        return None
    fields = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            return None
        key, val = line.split(":", 1)
        k = key.strip()
        if k in fields:
            return None
        fields[k] = val.strip().strip("\"'")
    return fields


class TestPackage(unittest.TestCase):
    """Verify plugin manifests, required docs, hooks config, and skill frontmatter."""

    def test_manifests_and_versions(self):
        with open(os.path.join(REPO_ROOT, "package.json"), encoding="utf-8") as fp:
            pkg_version = json.load(fp).get("version")

        for rel in MANIFESTS:
            with self.subTest(manifest=rel):
                path = os.path.join(REPO_ROOT, rel)
                self.assertTrue(os.path.isfile(path), f"missing manifest {rel}")
                with open(path, encoding="utf-8") as fp:
                    data = json.load(fp)
                self.assertTrue(data.get("name"), f"missing name in {rel}")
                if "version" in data:
                    self.assertEqual(
                        data["version"],
                        pkg_version,
                        f"{rel} version mismatch",
                    )

    def test_required_files_exist(self):
        for rel in REQUIRED_FILES:
            with self.subTest(file=rel):
                path = os.path.join(REPO_ROOT, rel)
                self.assertTrue(os.path.isfile(path), f"missing {rel}")

    def test_hooks_json_valid(self):
        hooks_json = os.path.join(REPO_ROOT, "hooks", "hooks.json")
        self.assertTrue(os.path.isfile(hooks_json), "missing hooks/hooks.json")
        with open(hooks_json, encoding="utf-8") as fp:
            hdata = json.load(fp)
        self.assertIn("hooks", hdata, "hooks/hooks.json missing top-level 'hooks' key")

    def test_skill_frontmatter(self):
        pattern = os.path.join(REPO_ROOT, "skills", "*", "SKILL.md")
        skill_paths = sorted(glob.glob(pattern))
        self.assertTrue(skill_paths, "no skills/*/SKILL.md files found")
        for skill_path in skill_paths:
            folder = os.path.basename(os.path.dirname(skill_path))
            with self.subTest(skill=folder):
                with open(skill_path, encoding="utf-8") as fp:
                    fm = parse_frontmatter(fp.read())
                self.assertIsNotNone(
                    fm,
                    f"invalid frontmatter in skills/{folder}/SKILL.md",
                )
                self.assertEqual(fm.get("name"), folder)
                desc = fm.get("description", "")
                self.assertTrue(desc, f"empty description in skills/{folder}/SKILL.md")
                self.assertLessEqual(len(desc.encode("utf-8")), MAX_DESC_BYTES)


if __name__ == "__main__":
    unittest.main()

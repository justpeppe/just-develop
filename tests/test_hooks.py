"""Cross-OS tests for hooks/run-hook.cmd and hooks/session-start."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
REPO_ROOT = TESTS_DIR.parent
RUN_HOOK = REPO_ROOT / "hooks" / "run-hook.cmd"
SESSION_START = REPO_ROOT / "hooks" / "session-start"
ROUTER = REPO_ROOT / "rules" / "AGENTS.md"


def expected_router_text() -> str:
    """Return the exact router text with trailing newlines trimmed."""
    return ROUTER.read_text(encoding="utf-8").rstrip("\n")


class CrossOsHookFileTests(unittest.TestCase):
    """Checks enforced on every platform."""

    def test_hook_scripts_exist_and_are_lf_only(self) -> None:
        for path in (RUN_HOOK, SESSION_START):
            self.assertTrue(path.is_file(), str(path))
            self.assertNotIn(b"\r", path.read_bytes(), str(path))

    def test_tracked_hook_scripts_have_exec_mode_in_git_index(self) -> None:
        result = subprocess.run(
            [
                "git",
                "-C",
                str(REPO_ROOT),
                "ls-files",
                "-s",
                "hooks/run-hook.cmd",
                "hooks/session-start",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        for line in result.stdout.splitlines():
            self.assertTrue(line.startswith("100755 "), f"expected 100755 index mode: {line}")


@unittest.skipIf(sys.platform == "win32", "Unix shell hook tests")
class UnixHookTests(unittest.TestCase):
    """Exercise PATH-independent execution, escaping, fail-open, and EPIPE on Unix."""

    def test_scripts_are_executable(self) -> None:
        for path in (RUN_HOOK, SESSION_START):
            mode = path.stat().st_mode
            self.assertTrue(mode & stat.S_IXUSR, f"{path} is not executable")

    def test_session_start_empty_path_from_repo_and_external_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as external:
            for cwd in (REPO_ROOT, Path(external)):
                result = subprocess.run(
                    ["/bin/bash", str(SESSION_START)],
                    cwd=cwd,
                    env={"PATH": ""},
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                payload = json.loads(result.stdout)
                hook_out = payload["hookSpecificOutput"]
                self.assertEqual(hook_out["hookEventName"], "SessionStart")
                self.assertEqual(hook_out["additionalContext"], expected_router_text())

    def test_run_hook_wrapper_with_empty_path_dir_and_posix_sh(self) -> None:
        with tempfile.TemporaryDirectory() as empty_path_dir:
            for argv in (
                ["/bin/bash", str(RUN_HOOK), "session-start"],
                ["/bin/sh", str(RUN_HOOK), "session-start"],
            ):
                env = {"PATH": empty_path_dir if argv[0] == "/bin/bash" else ""}
                result = subprocess.run(
                    argv,
                    cwd=REPO_ROOT,
                    env=env,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                payload = json.loads(result.stdout)
                self.assertEqual(
                    payload["hookSpecificOutput"]["additionalContext"],
                    expected_router_text(),
                )

    def test_no_bash_override_and_missing_router_fail_open_silently(self) -> None:
        disabled = subprocess.run(
            ["/bin/sh", str(RUN_HOOK), "session-start"],
            env={"PATH": "", "JUST_DEVELOP_NO_BASH": "1"},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(disabled.returncode, 0)
        self.assertEqual(disabled.stdout, "")

        with tempfile.TemporaryDirectory() as empty_root:
            missing = subprocess.run(
                ["/bin/bash", str(SESSION_START)],
                env={"PATH": "", "PLUGIN_ROOT": empty_root},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(missing.returncode, 0)
            self.assertEqual(missing.stdout, "")

    def test_json_escaping_preserves_special_characters_and_prevents_expansion(self) -> None:
        sample = 'Line "quoted" \\ slash\t\r\nUTF8: àèìòù\nLiteral $HOME `echo` $(id)\n'
        with tempfile.TemporaryDirectory() as plugin_root:
            rules = Path(plugin_root) / "rules" / "AGENTS.md"
            rules.parent.mkdir(parents=True)
            rules.write_bytes(sample.encode("utf-8"))
            result = subprocess.run(
                ["/bin/bash", str(SESSION_START)],
                env={"PATH": "", "PLUGIN_ROOT": plugin_root, "HOME": "/tmp/expanded"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(
                payload["hookSpecificOutput"]["additionalContext"],
                sample.rstrip("\n"),
            )

    def test_json_escaping_handles_control_characters(self) -> None:
        sample = "a\x01b\x1bc\x08d\x0ce\n"
        with tempfile.TemporaryDirectory() as plugin_root:
            rules = Path(plugin_root) / "rules" / "AGENTS.md"
            rules.parent.mkdir(parents=True)
            rules.write_bytes(sample.encode("utf-8"))
            result = subprocess.run(
                ["/bin/bash", str(SESSION_START)],
                env={"PATH": "", "PLUGIN_ROOT": plugin_root},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(
                payload["hookSpecificOutput"]["additionalContext"],
                "abc\x08d\x0ce",
            )

    def test_epipe_exits_cleanly_with_empty_stderr(self) -> None:
        with tempfile.TemporaryDirectory() as plugin_root:
            rules = Path(plugin_root) / "rules" / "AGENTS.md"
            rules.parent.mkdir(parents=True)
            rules.write_text(("x" * 80000) + "\n", encoding="utf-8")
            proc = subprocess.Popen(
                ["/bin/bash", str(SESSION_START)],
                env={"PATH": "", "PLUGIN_ROOT": plugin_root},
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            assert proc.stdout is not None and proc.stderr is not None
            proc.stdout.read(1)
            proc.stdout.close()
            stderr = proc.stderr.read()
            proc.stderr.close()
            self.assertEqual(proc.wait(timeout=10), 0)
            self.assertEqual(stderr, b"")

    def test_missing_script_name_exits_nonzero(self) -> None:
        result = subprocess.run(
            ["/bin/sh", str(RUN_HOOK)],
            env={"PATH": ""},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing script name", result.stderr)

        override = subprocess.run(
            ["/bin/sh", str(RUN_HOOK)],
            env={"PATH": "", "JUST_DEVELOP_NO_BASH": "1"},
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(override.returncode, 0)
        self.assertEqual(override.stdout, "")


@unittest.skipUnless(sys.platform == "win32", "Windows cmd.exe hook tests")
class WindowsHookTests(unittest.TestCase):
    """Exercise Windows cmd.exe execution of hooks/run-hook.cmd."""

    def test_no_bash_override_exits_zero_silently(self) -> None:
        env = dict(os.environ, JUST_DEVELOP_NO_BASH="1")
        result = subprocess.run(
            ["cmd.exe", "/c", str(RUN_HOOK), "session-start"],
            cwd=REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_session_start_outputs_valid_json(self) -> None:
        result = subprocess.run(
            ["cmd.exe", "/c", str(RUN_HOOK), "session-start"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(
            payload["hookSpecificOutput"]["additionalContext"],
            expected_router_text(),
        )

    def test_missing_script_name_exits_nonzero(self) -> None:
        result = subprocess.run(
            ["cmd.exe", "/c", str(RUN_HOOK)],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)

        override = subprocess.run(
            ["cmd.exe", "/c", str(RUN_HOOK)],
            cwd=REPO_ROOT,
            env=dict(os.environ, JUST_DEVELOP_NO_BASH="1"),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(override.returncode, 0, override.stderr)
        self.assertEqual(override.stdout, "")

    def test_where_lookup_skips_wsl_stub_and_uses_path_bash(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            pf = root / "pf"
            pf86 = root / "pf86"
            localapp = root / "localapp"
            windows_apps = localapp / "Microsoft" / "WindowsApps"
            good_bin = root / "good_bin"
            for folder in (pf, pf86, windows_apps, good_bin):
                folder.mkdir(parents=True)
            (windows_apps / "bash.cmd").write_text("@echo WRONG & exit /b 99\r\n", encoding="utf-8")
            (good_bin / "bash.cmd").write_text(
                '@echo {"hookSpecificOutput":'
                '{"hookEventName":"SessionStart","additionalContext":"from-where"}}\r\n',
                encoding="utf-8",
            )
            base_env = {
                "ProgramFiles": str(pf),
                "ProgramFiles(x86)": str(pf86),
                "LOCALAPPDATA": str(localapp),
                "SystemRoot": os.environ["SystemRoot"],
                "PATHEXT": os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD"),
            }
            chosen = subprocess.run(
                ["cmd.exe", "/c", str(RUN_HOOK), "session-start"],
                cwd=REPO_ROOT,
                env=dict(base_env, PATH=f"{windows_apps};{good_bin}"),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                chosen.returncode,
                0,
                f"stdout={chosen.stdout!r} stderr={chosen.stderr!r}",
            )
            payload = json.loads(chosen.stdout)
            self.assertEqual(payload["hookSpecificOutput"]["additionalContext"], "from-where")

            stub_only = subprocess.run(
                ["cmd.exe", "/c", str(RUN_HOOK), "session-start"],
                cwd=REPO_ROOT,
                env=dict(base_env, PATH=str(windows_apps)),
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                stub_only.returncode,
                0,
                f"stdout={stub_only.stdout!r} stderr={stub_only.stderr!r}",
            )
            self.assertEqual(stub_only.stdout, "")


if __name__ == "__main__":
    unittest.main()

"""Guardrail unit, regression, and CLI subprocess tests."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
GUARD_PATH = REPO_ROOT / "hooks" / "guardrail.py"


def _load_guardrail():
    spec = importlib.util.spec_from_file_location("guardrail", GUARD_PATH)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["guardrail"] = mod
    spec.loader.exec_module(mod)
    return mod


def _run_hook(payload: dict, extra_args: list[str] | None = None) -> dict:
    cmd = [sys.executable, "-X", "utf8", "-I", str(GUARD_PATH), *(extra_args or [])]
    out = subprocess.run(
        cmd,
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    ).stdout
    return json.loads(out)


CMD_DENY = (
    "git push",
    "git \\push",
    "git `push",
    "`git push",
    "`git -C repo `push",
    "git `\n  push",
    "& git push",
    'git "p`ush"',
    "git -C x merge",
    "push --force",
    "reset --hard",
    'git reset "--`hard"',
    "git reset --\\hard",
    'git -C "C:/my repo" clean -fd',
    'git clean "-f`d"',
    'git clean "-`fd"',
    "git --no-pager -C repo branch -D old",
    'git branch "-`D" old',
    'git checkout "-`f" main',
    "git checkout \\.",
    "git checkout \\./src",
    "git checkout `.\\src",
    "git -C repo push origin main",
    "cd a && git merge b",
    "git.exe push",
    "C:/Git/bin/git.exe push",
    '"C:/Program Files/Git/bin/git.exe" push',
    "C:/Program\\ Files/Git/bin/git push",
    "git checkout Main.py",
    "git checkout -b x",
    "git checkout hooks",
    "git checkout main",
    "git checkout v1.2.0",
    "git checkout release/1.2",
    "git switch -c x",
    "git switch dev",
    "git switch -f dev",
    "git switch --discard-changes dev",
    "git branch demo",
    "git branch -d old",
    "git branch -m old new",
    "git worktree add -B main ../wt",
    "git worktree remove -f ../wt",
    "git worktree remove --force ../wt",
    "git worktree add -f ../wt main",
    "git stash drop",
    "git stash clear",
    "git stash pop",
    "git -c x=y push",
    "git reset --hard",
    "git clean -fd",
    "git branch -D old",
    "git branch -f main HEAD~1",
    "git branch -df old",
    "git branch -M old main",
    "git checkout -B main",
    "git checkout .",
    "git checkout ./src",
    "git checkout -- Main.py",
    "git checkout HEAD -- Main.py",
    "git checkout -f main",
    "git restore .",
    "git restore Main.py",
    "git restore -SW Main.py",
    "git restore -sSTABLE Main.py",
    "echo ok\ngit push",
    "# it's ok\ngit push",
    "# it's ok\ngit merge x",
    "(cd a && git push)",
    "echo $(git merge dev)",
    'echo "$(git merge dev)"',
    "echo `git push`",
    "curl https://host/r#readme && git push",
    "FOO=1 git stash drop",
    "env FOO=1 git stash drop",
    "env -u FOO git push",
    'env -S "git push"',
    'env --split-string="git push"',
    "sudo git stash drop",
    "sudo -u root git push",
    "exec -a argv0 git push",
    "sh -c 'git stash drop'",
    "sh -c'git push'",
    'bash -c"git push"',
    'bash -lc "cd a && git stash drop"',
    'bash -c "git branch evil && git branch -l"',
    'bash -c "git branch evil; git branch --list"',
    'bash -c "git restore . && git restore -S x"',
    'powershell -Command "git restore . ; git restore -S x"',
    'cmd /c "git stash drop"',
    'cmd /d/c"git push"',
    'cmd.exe /d /s /c "git branch demo"',
    'cmd /c "git checkout -b x"',
    'cmd /c "git push"',
    'cmd /c"git push"',
    'cmd /k"git branch x"',
    "powershell -Command \"& 'git' push\"",
    "powershell -Command \"&'git' checkout -b x\"",
    "powershell -Command \"& 'C:\\Program Files\\Git\\bin\\git.exe' push\"",
    'powershell -ExecutionPolicy Bypass -Command "git push"',
    'Write-Output @"\n$(git merge dev)\n"@',
    'Write-Output @"\n`git push`\n"@',
    'git commit -m "C:\\dir\\" && git push && echo "',
    "git commit --no-verify -m x",
    "git commit -m x --no-verify",
    "git commit -n -m x",
    "git commit -m x -n",
    "git commit -nm x",
    "git commit -an",
    "git commit -anm x",
    "git -C repo commit -n -m x",
    "git commit --no-ver -m x",
    'bash -c "git commit -n -m x"',
    "FOO=1 git commit --no-verify",
    "git -c core.hooksPath=NUL commit -m x",
    "git -c core.hookspath=/dev/null commit -m x",
    "git config core.hooksPath NUL",
    "git config --global core.hooksPath /dev/null",
    "git config --unset core.hooksPath",
    "git -c alias.p=push p",
    "git config alias.p push",
    "git -c include.path=x.cfg commit -m x",
    "git -c core.fsmonitor=x status",
    'bash -c "git -c core.hooksPath=NUL commit -m x"',
    "git rebase main",
    "git rebase -i HEAD~3",
    "git update-ref refs/heads/main HEAD",
    "git tag -d v4.0.0",
    "git tag --delete v4.0.0",
    "git tag -f v1",
    "git reset --keep",
    "git reset --merge",
    "git filter-branch --all",
    "git reflog expire --expire=now --all",
    "git reflog delete HEAD@{1}",
    "SKIP=ruff git commit -m x",
    "PRE_COMMIT_ALLOW_NO_CONFIG=1 git commit -m x",
    "env SKIP=ruff git commit -m x",
    "$env:SKIP='ruff'; git commit -m x",
    "Start-Process git -ArgumentList push",
    "Start-Process -FilePath git -ArgumentList 'merge','dev'",
    "python -c \"import subprocess; subprocess.run(['git','push'])\"",
    "python3 -c 'import os; os.system(\"git push\")'",
    "node -e \"require('child_process').execSync('git push')\"",
    # Audit regression bypasses.
    'bash -c \'git commit -m "a;b" -n\'',
    'sh -c "bash -c \'git push\'"',
    'sh -c "bash -c \\"git push\\""',
    "sh -ce 'git push'",
    "bash -ce 'git push'",
    'Write-Host "hi`"" ; git push',
    "git 2>&1 push",
    "git commit 2>&1 -n",
    "/usr/bin/env git push",
    'SKIP=ruff bash -c "git commit -m x"',
)

CMD_ALLOW = (
    'git commit -m "mentions --no-verify only"',
    'git commit -m "do not use -n or --no-verify"',
    "git commit -m --no-verify",
    "git commit -mn",
    "git commit -uno -m x",
    'git commit -am "x -n"',
    "git commit --amend --no-edit",
    "git commit -m x -- -n",
    "git log -n 5",
    "cat <<'EOF'\ngit commit --no-verify\nEOF",
    "git add -N .",
    "git add -N -- . ':(exclude).scratch'",
    "git status",
    "git config --get core.hooksPath",
    "git config user.name",
    "git config --list",
    "git tag",
    "git tag -l",
    "git reflog",
    "git reflog show",
    "git rebase --help",
    "git reset HEAD file.txt",
    "git reset --soft HEAD~1",
    "git -C repo status",
    "git -c color.ui=always diff",
    "git diff --stat",
    "git log --oneline",
    "python -c \"print('git push is blocked here')\"",
    'python3 -c "import importlib; spec.loader.exec_module(mod)"',
    "Start-Process notepad",
    "SKIPPED=1 git status",
    "git branch",
    "git branch -a",
    "git branch -v",
    "git branch --list",
    "git branch --show-current",
    "git branch --contains main",
    "git worktree list",
    "git worktree add -b x ../wt",
    "git worktree remove ../wt",
    "git push --help",
    "git merge -h",
    "git checkout --help",
    "git switch --help",
    "git pull",
    "git stash",
    "git commit -m push",
    'git commit -m "avoid git push, push --force and reset --hard"',
    'git commit -m "a\ngit push; (git merge)"',
    'git commit -m "line1`ngit push"',
    "git commit -m 'block `git push` in tests'",
    'git commit -m "fix \\"quote\\" wording"',
    "cd C:\\Repos\\GIT\\app",
    "git restore --staged Main.py",
    "git restore -S .",
    "git log --merges",
    "cat <<'EOF'\ngit push\nEOF",
    "Set-Content out.txt @'\ngit push\n'@",
    'Write-Output @"\ngit merge dev\n"@',
    'powershell -ExecutionPolicy Bypass -Command "git status"',
)

SEC_CMD_DENY = (
    "Get-Content C:\\app\\settings.ini",
    "Get-Content settings.`ini",
    "cat .`env",
    "python -c \"print(open('settings.ini').read())\"",
    "python -c \"--exclude=open('settings.ini').read()\"",
    "git show HEAD:.env",
    'git commit -m "$(Get-Content settings.ini)"',
    'git commit -m "`cat .env`"',
    'git commit -m "C:\\dir\\" && cat .env && echo "',
    'git commit -F settings.ini -m "ok"',
    'git commit --author "-m" settings.ini',
    'git commit -m "ok" -- -m settings.ini',
    'git commit -m "ok" && type settings.ini',
    'git commit -m "ok" https://x#y && type settings.ini',
    'git commit -m "ok" < settings.ini',
    "grep --exclude=*.ini foo settings.ini",
    "python x.py -Exclude settings.ini",
    "git grep foo settings.ini",
    "git grep -f settings.ini",
    "git grep -f.env foo",
    "findstr foo settings.ini",
    "findstr -g:settings.ini *",
    "findstr -f:settings.ini foo",
    "git log -p -- .env",
    "write-output (Get-Content .env)",
    "echo (cat .env)",
    'Where-Object { $_ -eq "a.ini" }',
    'Where-Object { (Get-Content settings.ini) -ne "x" }',
    "Select-String -Pattern foo -Path settings.ini",
    "Select-String -Pattern:foo settings.ini",
    "Select-String -Path a.txt, settings.ini foo",
    "rg -efoo settings.ini",
    "rg -nf settings.ini .",
    "rg --ignore-file settings.ini foo .",
    "findstr /C:foo settings.ini bar.txt",
    'Where-Object { [IO.File]::ReadAllText(".env") -ne "x" }',
    "git log -U1 -- .env",
    "Get-ChildItem -Path settings.ini",
    "Get-Content a.txt,settings.ini",
    # Audit regression bypasses.
    'echo "SECRET=1" > .env',
    'echo "hi`"" > .env',
    "ls > settings.ini",
    "findstr foo bar.txt /app/.env",
    "cat !settings.ini",
    "rg --file=pat.txt .env",
    "rg -fpat.txt .env",
    "rg -nf pat.txt .env",
    "rg -nfpat.txt .env",
    "rg -ng .env foo",
    "grep --file=pat.txt .env",
    'git commit -am"team" .env',
)

SEC_CMD_ALLOW = (
    "git show HEAD:.env.example",
    'git grep -n foo -- ":!*.ini"',
    'git grep -n foo -- ":(exclude)*.ini"',
    'grep -R --exclude="*.ini" foo .',
    "rg --glob=!*.ini foo",
    'rg --glob="!*.ini" foo',
    "rg -g=!*.ini foo",
    'git commit -m "note about .ini and .env"',
    'git commit -am "fix .ini prose"',
    'git -C repo commit -am "line1\nfix config.ini and .env.local"',
    "echo settings.ini",
    'git log --grep="settings.ini"',
    'git grep "settings.ini"',
    'findstr /s "settings.ini" *.py',
    'Get-ChildItem | Where-Object { $_.Extension -ne ".ini" }',
    'Where-Object { $_.Name -notlike "*.ini" }',
    'Select-String -Pattern "x.ini" -Path *.pas',
    'Select-String "settings.ini" *.pas',
    "# comment about settings.ini and .env\nWrite-Output ok",
    "Get-Content foo.ini.example,bar.env.sample",
    "Get-ChildItem -Exclude *.ini,*.env",
)


class TestGuardrail(unittest.TestCase):
    """Verify dangerous git, secret access, JSONL reads, and client schemas."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.guard = _load_guardrail()

    def _denied(self, payload: dict) -> bool:
        allowed, _ = self.guard.check_payload(payload)
        return not allowed

    def _assert_cmd_pair(self, cmd: str, expect_denied: bool) -> None:
        claude_p = {"tool_input": {"command": cmd}}
        agy_p = {"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}}
        self.assertEqual(self._denied(claude_p), expect_denied)
        self.assertEqual(self._denied(agy_p), expect_denied)

    def test_dangerous_commands_blocked(self) -> None:
        for cmd in CMD_DENY:
            with self.subTest(cmd=cmd):
                self._assert_cmd_pair(cmd, True)

    def test_safe_commands_allowed(self) -> None:
        for cmd in CMD_ALLOW:
            with self.subTest(cmd=cmd):
                self._assert_cmd_pair(cmd, False)

    def test_secret_commands_blocked(self) -> None:
        for cmd in SEC_CMD_DENY:
            with self.subTest(cmd=cmd):
                self._assert_cmd_pair(cmd, True)

    def test_secret_inspect_commands_allowed(self) -> None:
        for cmd in SEC_CMD_ALLOW:
            with self.subTest(cmd=cmd):
                self._assert_cmd_pair(cmd, False)

    def test_tool_payloads_and_jsonl_limits(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            big_jsonl = str(td_path / "big.jsonl")
            exact_jsonl = str(td_path / "exact.jsonl")
            over_jsonl = str(td_path / "over.jsonl")
            small_jsonl = str(td_path / "small.jsonl")
            big_log = str(td_path / "big.log")
            big_txt = str(td_path / "big.txt")
            Path(big_jsonl).write_text('{"a":1}\n' * 15000, encoding="utf-8")
            Path(exact_jsonl).write_bytes(b"x" * (100 * 1024))
            Path(over_jsonl).write_bytes(b"x" * (100 * 1024 + 1))
            Path(small_jsonl).write_text('{"a":1}\n', encoding="utf-8")
            Path(big_log).write_text("line\n" * 30000, encoding="utf-8")
            Path(big_txt).write_text("line\n" * 30000, encoding="utf-8")

            def agy_read(path: str, **extra: object) -> dict:
                return {
                    "toolCall": {"name": "read_file", "args": {"Path": path, **extra}}
                }

            def agy_view(path: str, **extra: object) -> dict:
                return {
                    "toolCall": {
                        "name": "view_file",
                        "args": {"AbsolutePath": path, **extra},
                    }
                }

            def agy_grep(path: str) -> dict:
                return {
                    "toolCall": {"name": "grep_search", "args": {"SearchPath": path}}
                }

            deny_payloads = (
                agy_view("C:/app/settings.ini"),
                agy_read("C:\\app\\config.ini"),
                agy_read("C:/app/.env"),
                agy_read("C:/app/.env.local"),
                {"tool_name": "Read", "tool_input": {"file_path": "C:/app/.env.local"}},
                agy_grep("C:/app/settings.ini"),
                agy_grep("C:/app/.env"),
                agy_grep("C:/app/.env.local"),
                {"toolCall": {"name": "find_by_name", "args": {"Pattern": "*.ini"}}},
                {
                    "toolCall": {
                        "name": "call_mcp_tool",
                        "args": {
                            "ToolName": "some_read",
                            "Arguments": {"path": "srvc:\\app\\db.ini"},
                        },
                    }
                },
                agy_read(big_jsonl),
                agy_read(over_jsonl),
                agy_view(big_jsonl),
                {"toolCall": {"name": "read_file", "args": {"TargetFile": big_jsonl}}},
                agy_read(big_jsonl, StartLine=1, EndLine=101),
                agy_read(big_jsonl, StartLine=5, EndLine=3),
                agy_read(big_jsonl, StartLine=0, EndLine=50),
                agy_read(big_jsonl, StartLine="1"),
                {
                    "tool_name": "Read",
                    "tool_input": {"file_path": big_jsonl, "limit": 101},
                },
            )
            allow_payloads = (
                agy_read("C:/app/settings.ini.example"),
                agy_read("C:/app/.env.example"),
                agy_read("C:/app/.env.sample"),
                agy_read("C:/app/.env.template"),
                agy_read("C:/app/.env.dist"),
                agy_grep("C:/app/.env.example"),
                {
                    "tool_name": "Grep",
                    "tool_input": {"pattern": "foo", "glob": "!*.env"},
                },
                {"tool_name": "Glob", "tool_input": {"pattern": "!*.ini"}},
                agy_read(exact_jsonl),
                agy_read(big_jsonl, StartLine=1, EndLine=100),
                agy_read(big_jsonl, start_line=1, end_line=50),
                agy_view(big_jsonl, StartLine="1", EndLine="50"),
                {
                    "tool_name": "Read",
                    "tool_input": {"file_path": big_jsonl, "offset": 1, "limit": 50},
                },
                agy_read(small_jsonl),
                agy_read(big_log),
                agy_read(big_txt),
            )
            for p in deny_payloads:
                with self.subTest(deny=p):
                    self.assertTrue(self._denied(p))
            for p in allow_payloads:
                with self.subTest(allow=p):
                    self.assertFalse(self._denied(p))

    def test_hook_matcher_coverage(self) -> None:
        claude_hooks = json.loads(
            (REPO_ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8")
        )
        matcher = claude_hooks["hooks"]["PreToolUse"][0]["matcher"]
        for tool in ("Bash", "PowerShell", "Read", "Grep", "Glob"):
            self.assertIn(tool, matcher.split("|"))

        agy_hooks = json.loads((REPO_ROOT / "hooks.json").read_text(encoding="utf-8"))
        agy_matcher = agy_hooks["just-develop-guardrail"]["PreToolUse"][0]["matcher"]
        expected_agy = (
            "run_command",
            "read_file",
            "view_file",
            "grep_search",
            "find_by_name",
        )
        for tool in expected_agy:
            self.assertIn(tool, agy_matcher.split("|"))

    def test_cli_formats_and_malformed_stdin(self) -> None:
        for bad_raw in ("", "not-json", "[]"):
            res = subprocess.run(
                [sys.executable, "-X", "utf8", "-I", str(GUARD_PATH)],
                input=bad_raw,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            ).stdout
            self.assertEqual(json.loads(res), {})

        c_deny = _run_hook(
            {"tool_input": {"command": "git push"}}, ["--client", "claude"]
        )
        c_allow = _run_hook(
            {"tool_input": {"command": "git status"}}, ["--client", "claude"]
        )
        self.assertEqual(c_deny["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(c_allow, {})

        x_deny = _run_hook(
            {"tool_input": {"command": "git push"}}, ["--client", "codex"]
        )
        self.assertEqual(x_deny["hookSpecificOutput"]["permissionDecision"], "deny")

        a_deny = _run_hook(
            {"toolCall": {"name": "run_command", "args": {"CommandLine": "cat .env"}}},
            ["--client", "agy"],
        )
        a_allow = _run_hook(
            {
                "toolCall": {
                    "name": "run_command",
                    "args": {"CommandLine": "git status"},
                }
            },
            ["--client", "agy"],
        )
        self.assertEqual(a_deny["decision"], "deny")
        self.assertEqual(a_allow, {"decision": "allow"})


if __name__ == "__main__":
    unittest.main()

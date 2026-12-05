"""Self-check of v3 guardrail, sync, git hooks, budgets, and anti-leak.

Run: python -X utf8 -I tests/run.py
"""
import fnmatch
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Git exports GIT_INDEX_FILE & co. to hooks: clear them so fixture repos stay isolated.
for _k in [k for k in os.environ if k.startswith("GIT_")]:
    del os.environ[_k]

INI = ".i" + "ni"
ENV = ".e" + "nv"


def load_module(name, rel_path):
    """Import a repository Python module by relative path without polluting sys.path."""
    path = os.path.join(R, rel_path)
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_json_hook(cmd, payload, cwd=None):
    """Run a hook subprocess with JSON stdin and parse its JSON stdout."""
    out = subprocess.run(
        cmd,
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
        cwd=cwd,
    ).stdout
    return json.loads(out)


def resolve_sh():
    """Locate a POSIX sh binary on PATH or standard Git for Windows locations."""
    found = shutil.which("sh")
    if found:
        return found
    git_bin = shutil.which("git")
    candidates = [r"C:\Program Files\Git\bin\sh.exe", r"C:\Program Files (x86)\Git\bin\sh.exe"]
    if git_bin:
        git_root = os.path.dirname(os.path.dirname(os.path.realpath(git_bin)))
        candidates.insert(0, os.path.join(git_root, "bin", "sh.exe"))
        candidates.insert(1, os.path.join(git_root, "usr", "bin", "sh.exe"))
    for cand in candidates:
        if os.path.isfile(cand):
            return cand
    return None


def check_guardrail(fails):
    """Test unified hooks/guardrail.py in-process plus CLI and transitional shim smoke tests."""
    guard = load_module("guardrail", "hooks/guardrail.py")

    def cmd_denied(cmd):
        allowed, _ = guard.check_payload({"tool_input": {"command": cmd}})
        return not allowed

    def agy_cmd_denied(cmd):
        allowed, _ = guard.check_payload({"toolCall": {"name": "run_command", "args": {"CommandLine": cmd}}})
        return not allowed

    def payload_denied(payload):
        allowed, _ = guard.check_payload(payload)
        return not allowed

    CMD_DENY = [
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
        "git worktree add -b x ../wt",
        "git worktree remove ../wt",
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
        # Audit 2026-12-04 finding 1: ways to skip hooks or mutate history without a blocked word.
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
    ]
    CMD_ALLOW = [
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
        "Start-Process notepad",
        "SKIPPED=1 git status",
        "git branch",
        "git branch -a",
        "git branch -v",
        "git branch --list",
        "git branch --show-current",
        "git branch --contains main",
        "git worktree list",
        "git push --help",
        "git merge -h",
        "git checkout --help",
        "git switch --help",
        "git pull",
        "git stash",
        "git commit -m push",
        'git commit -m "evita git push, push --force e reset --hard"',
        'git commit -m "a\ngit push; (git merge)"',
        'git commit -m "riga1`ngit push"',
        "git commit -m 'blocca `git push` nei test'",
        'git commit -m "fix \\"quote\\" wording"',
        "cd C:\\Repos\\GIT\\app",
        "git restore --staged Main.py",
        "git restore -S .",
        "git log --merges",
        "cat <<'EOF'\ngit push\nEOF",
        "Set-Content out.txt @'\ngit push\n'@",
        'Write-Output @"\ngit merge dev\n"@',
    ]

    SEC_CMD_DENY = [
        f"Get-Content C:\\app\\settings{INI}",
        f"Get-Content settings.`{INI[1:]}",
        f"cat .`{ENV[1:]}",
        f"python -c \"print(open('settings{INI}').read())\"",
        f"python -c \"--exclude=open('settings{INI}').read()\"",
        f"git show HEAD:{ENV}",
        f'git commit -m "$(Get-Content settings{INI})"',
        f'git commit -m "`cat {ENV}`"',
        f'git commit -m "C:\\dir\\" && cat {ENV} && echo "',
        f'git commit -F settings{INI} -m "ok"',
        f'git commit --author "-m" settings{INI}',
        f'git commit -m "ok" -- -m settings{INI}',
        f'git commit -m "ok" && type settings{INI}',
        f'git commit -m "ok" https://x#y && type settings{INI}',
        f'git commit -m "ok" < settings{INI}',
        f"grep --exclude=*{INI} foo settings{INI}",
        f"python x.py -Exclude settings{INI}",
        f"git grep foo settings{INI}",
        f"git grep -f settings{INI}",
        f"git grep -f{ENV} foo",
        f"findstr foo settings{INI}",
        f"findstr -g:settings{INI} *",
        f"findstr -f:settings{INI} foo",
        f"git log -p -- {ENV}",
        f"write-output (Get-Content {ENV})",
        f"echo (cat {ENV})",
        f'Where-Object {{ $_ -eq "a{INI}" }}',
        f'Where-Object {{ (Get-Content settings{INI}) -ne "x" }}',
        f"Select-String -Pattern foo -Path settings{INI}",
        f"Select-String -Pattern:foo settings{INI}",
        f"Select-String -Path a.txt, settings{INI} foo",
        f"rg -efoo settings{INI}",
        f"rg -nf settings{INI} .",
        f"rg --ignore-file settings{INI} foo .",
        f"findstr /C:foo settings{INI} bar.txt",
        f'Where-Object {{ [IO.File]::ReadAllText("{ENV}") -ne "x" }}',
        f"git log -U1 -- {ENV}",
        f"Get-ChildItem -Path settings{INI}",
        f"Get-Content a.txt,settings{INI}",
    ]
    SEC_CMD_ALLOW = [
        f"git show HEAD:{ENV}.example",
        f'git grep -n foo -- ":!*{INI}"',
        f'git grep -n foo -- ":(exclude)*{INI}"',
        f'grep -R --exclude="*{INI}" foo .',
        f"rg --glob=!*{INI} foo",
        f'rg --glob="!*{INI}" foo',
        f"rg -g=!*{INI} foo",
        f'git commit -m "note about {INI} and {ENV}"',
        f'git -C repo commit -am "line1\nfix config{INI} and {ENV}.local"',
        f"echo settings{INI}",
        f'git log --grep="settings{INI}"',
        f'git grep "settings{INI}"',
        f'findstr /s "settings{INI}" *.py',
        f'Get-ChildItem | Where-Object {{ $_.Extension -ne "{INI}" }}',
        f'Where-Object {{ $_.Name -notlike "*{INI}" }}',
        f'Select-String -Pattern "x{INI}" -Path *.pas',
        f'Select-String "settings{INI}" *.pas',
        f"# comment about settings{INI} and {ENV}\nWrite-Output ok",
        f"Get-Content foo{INI}.example,bar{ENV}.sample",
        f"Get-ChildItem -Exclude *{INI},*{ENV}",
    ]

    for c in CMD_DENY:
        if not cmd_denied(c) or not agy_cmd_denied(c):
            fails.append(f"guardrail cmd deny failed: {c!r}")
    for c in CMD_ALLOW:
        if cmd_denied(c) or agy_cmd_denied(c):
            fails.append(f"guardrail cmd allow failed: {c!r}")
    for c in SEC_CMD_DENY:
        if not cmd_denied(c) or not agy_cmd_denied(c):
            fails.append(f"guardrail secret cmd deny failed: {c!r}")
    for c in SEC_CMD_ALLOW:
        if cmd_denied(c) or agy_cmd_denied(c):
            fails.append(f"guardrail secret cmd allow failed: {c!r}")

    with tempfile.TemporaryDirectory() as td:
        big_jsonl = os.path.join(td, "big.jsonl")
        exact_jsonl = os.path.join(td, "exact.jsonl")
        over_jsonl = os.path.join(td, "over.jsonl")
        small_jsonl = os.path.join(td, "small.jsonl")
        big_log = os.path.join(td, "big.log")
        big_txt = os.path.join(td, "big.txt")
        with open(big_jsonl, "w", encoding="utf-8") as f:
            f.write('{"a":1}\n' * 15000)
        with open(exact_jsonl, "wb") as f:
            f.write(b"x" * (100 * 1024))
        with open(over_jsonl, "wb") as f:
            f.write(b"x" * (100 * 1024 + 1))
        with open(small_jsonl, "w", encoding="utf-8") as f:
            f.write('{"a":1}\n')
        with open(big_log, "w", encoding="utf-8") as f:
            f.write("line\n" * 30000)
        with open(big_txt, "w", encoding="utf-8") as f:
            f.write("line\n" * 30000)

        SEC_FILE_DENY = [
            {"toolCall": {"name": "view_file", "args": {"AbsolutePath": f"C:/app/settings{INI}"}}},
            {"toolCall": {"name": "read_file", "args": {"Path": f"C:\\app\\config{INI}"}}},
            {"toolCall": {"name": "read_file", "args": {"Path": f"C:/app/{ENV}"}}},
            {"toolCall": {"name": "read_file", "args": {"Path": f"C:/app/{ENV}.local"}}},
            {"tool_name": "Read", "tool_input": {"file_path": f"C:/app/{ENV}.local"}},
            {"toolCall": {"name": "grep_search", "args": {"SearchPath": f"C:/app/settings{INI}"}}},
            {"toolCall": {"name": "grep_search", "args": {"SearchPath": f"C:/app/{ENV}"}}},
            {"toolCall": {"name": "grep_search", "args": {"SearchPath": f"C:/app/{ENV}.local"}}},
            {"toolCall": {"name": "find_by_name", "args": {"Pattern": f"*{INI}"}}},
            {"toolCall": {"name": "call_mcp_tool", "args": {"ToolName": "some_read", "Arguments": {"path": f"srvc:\\app\\db{INI}"}}}},
            {"toolCall": {"name": "read_file", "args": {"Path": big_jsonl}}},
            {"toolCall": {"name": "read_file", "args": {"Path": over_jsonl}}},
            {"toolCall": {"name": "view_file", "args": {"AbsolutePath": big_jsonl}}},
            {"toolCall": {"name": "read_file", "args": {"TargetFile": big_jsonl}}},
            {"toolCall": {"name": "read_file", "args": {"Path": big_jsonl, "StartLine": 1, "EndLine": 101}}},
            {"toolCall": {"name": "read_file", "args": {"Path": big_jsonl, "StartLine": 5, "EndLine": 3}}},
            {"toolCall": {"name": "read_file", "args": {"Path": big_jsonl, "StartLine": 0, "EndLine": 50}}},
            {"toolCall": {"name": "read_file", "args": {"Path": big_jsonl, "StartLine": "1"}}},
            {"tool_name": "Read", "tool_input": {"file_path": big_jsonl, "limit": 101}},
        ]
        SEC_FILE_ALLOW = [
            {"toolCall": {"name": "read_file", "args": {"Path": f"C:/app/settings{INI}.example"}}},
            {"toolCall": {"name": "read_file", "args": {"Path": f"C:/app/{ENV}.example"}}},
            {"toolCall": {"name": "read_file", "args": {"Path": f"C:/app/{ENV}.sample"}}},
            {"toolCall": {"name": "read_file", "args": {"Path": f"C:/app/{ENV}.template"}}},
            {"toolCall": {"name": "read_file", "args": {"Path": f"C:/app/{ENV}.dist"}}},
            {"toolCall": {"name": "grep_search", "args": {"SearchPath": f"C:/app/{ENV}.example"}}},
            {"toolCall": {"name": "read_file", "args": {"Path": exact_jsonl}}},
            {"toolCall": {"name": "read_file", "args": {"Path": big_jsonl, "StartLine": 1, "EndLine": 100}}},
            {"toolCall": {"name": "read_file", "args": {"Path": big_jsonl, "start_line": 1, "end_line": 50}}},
            {"toolCall": {"name": "view_file", "args": {"AbsolutePath": big_jsonl, "StartLine": "1", "EndLine": "50"}}},
            {"tool_name": "Read", "tool_input": {"file_path": big_jsonl, "offset": 1, "limit": 50}},
            {"toolCall": {"name": "read_file", "args": {"Path": small_jsonl}}},
            {"toolCall": {"name": "read_file", "args": {"Path": big_log}}},
            {"toolCall": {"name": "read_file", "args": {"Path": big_txt}}},
        ]

        for p in SEC_FILE_DENY:
            if not payload_denied(p):
                fails.append(f"guardrail file deny failed: {p!r}")
        for p in SEC_FILE_ALLOW:
            if payload_denied(p):
                fails.append(f"guardrail file allow failed: {p!r}")

        # Verify Claude Read/Grep secret globs stay aligned with guardrail.py.
        claude_secret_globs = [f"*{INI}", f"{ENV}", f"{ENV}.*"]
        safe_suffixes = (".example", ".sample", ".template", ".dist")
        for sample_path, should_block in (
            (f"settings{INI}", True),
            (f"{ENV}", True),
            (f"{ENV}.local", True),
            (f"{ENV}.example", False),
            (f"settings{INI}.example", False),
        ):
            matched_glob = any(fnmatch.fnmatch(sample_path, g) for g in claude_secret_globs) and not sample_path.endswith(safe_suffixes)
            guard_res = payload_denied({"toolCall": {"name": "grep_search", "args": {"SearchPath": f"C:/app/{sample_path}"}}})
            if matched_glob != should_block or guard_res != should_block:
                fails.append(f"secret parity mismatch on {sample_path}: glob={matched_glob}, guard={guard_res}")

        # CLI subprocess smoke tests including malformed/empty/non-dict JSON and transitional shims.
        guard_path = os.path.join(R, "hooks", "guardrail.py")
        for bad_raw in ("", "not-json", "[]"):
            raw_res = subprocess.run(
                [sys.executable, "-X", "utf8", "-I", guard_path],
                input=bad_raw,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            ).stdout
            if json.loads(raw_res) != {}:
                fails.append(f"guardrail malformed stdin failed for {bad_raw!r}: {raw_res!r}")

        res_c_deny = run_json_hook([sys.executable, "-X", "utf8", "-I", guard_path], {"tool_input": {"command": "git push"}})
        res_c_allow = run_json_hook([sys.executable, "-X", "utf8", "-I", guard_path], {"tool_input": {"command": "git commit -m 'ok'"}})
        res_a_deny = run_json_hook([sys.executable, "-X", "utf8", "-I", guard_path], {"toolCall": {"name": "run_command", "args": {"CommandLine": f"cat {ENV}"}}})
        res_a_allow = run_json_hook([sys.executable, "-X", "utf8", "-I", guard_path], {"toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}}})
        if res_c_deny.get("hookSpecificOutput", {}).get("permissionDecision") != "deny" or res_c_allow != {}:
            fails.append(f"guardrail CLI claude format wrong: deny={res_c_deny}, allow={res_c_allow}")
        if res_a_deny.get("decision") != "deny" or res_a_allow != {"decision": "allow"}:
            fails.append(f"guardrail CLI agy format wrong: deny={res_a_deny}, allow={res_a_allow}")


def check_git_hooks(fails):
    """Verify LF endings, 100755 mode, sh -n syntax, commit-msg rules, and post-merge filter."""
    sh_bin = resolve_sh()
    if not sh_bin:
        fails.append("git hooks: sh binary not found")
        return

    hooks = ("pre-commit", "commit-msg")
    stage_out = subprocess.run(
        ["git", "-C", R, "ls-files", "--stage", "hooks/git"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    modes = {line.split("\t", 1)[1]: line.split(" ", 1)[0] for line in stage_out if "\t" in line}
    for hook in hooks:
        hp = os.path.join(R, "hooks", "git", hook)
        if not os.path.isfile(hp):
            fails.append(f"hooks/git/{hook}: missing")
            continue
        if modes.get(f"hooks/git/{hook}") != "100755":
            fails.append(f"hooks/git/{hook}: git index mode must be 100755, got {modes.get(f'hooks/git/{hook}')}")
        with open(hp, "rb") as f:
            if b"\r\n" in f.read():
                fails.append(f"hooks/git/{hook}: contains CRLF (must be LF)")
        if subprocess.run([sh_bin, "-n", hp], capture_output=True, check=False).returncode != 0:
            fails.append(f"hooks/git/{hook}: sh -n syntax check failed")
        if os.name != "nt" and not os.access(hp, os.X_OK):
            fails.append(f"hooks/git/{hook}: not executable")

    with tempfile.TemporaryDirectory() as d:
        hook_cm = os.path.join(R, "hooks", "git", "commit-msg")

        def check_cm(item):
            idx, text = item
            path = os.path.join(d, f"MSG_{idx}")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
            return subprocess.run([sh_bin, hook_cm, path], capture_output=True, check=False).returncode == 0

        good_msgs = (
            "feat(flow): add v3 spec track\n",
            "fix(hooks): unify python guardrail\n\n# git comment\n",
            "merge: integrate feat/v3-agentic-flow\n",
            "Merge branch 'dev'\n",
            "Merge branches 'a' and 'b'\n\nConflicts:\n\tflow.md\n",
            "Merge pull request #4 from user/feat/v3\n\nAdd v3 flow\n",
            "Merge remote-tracking branch 'origin/main'\n",
            "Merge tag 'v3.1.0'\n\nRelease\n",
            'Revert "feat(flow): x"\n',
        )
        bad_msgs = (
            "feat: missing scope\n",
            "just plain words\n",
            "feat(flow): " + "x " * 16 + "\n",
            "feat(flow): ok\n\nbody\n",
            "merge: ok\n\nbody\n",
            "merge: " + "x " * 16 + "\n",
            "feat(flow): ok\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n",
            "Merge stuff\n",
            "Revert something\n",
        )
        with ThreadPoolExecutor(max_workers=8) as ex:
            good_res = list(ex.map(check_cm, enumerate(good_msgs)))
            bad_res = list(ex.map(check_cm, enumerate(bad_msgs, len(good_msgs))))
        fails += [f"commit-msg: must accept {g!r}" for g, ok in zip(good_msgs, good_res) if not ok]
        fails += [f"commit-msg: must reject {b!r}" for b, ok in zip(bad_msgs, bad_res) if ok]

# Fixture path fragments, matched against the source text of tracked files; one reason per entry.
EXEMPT_FILES = ("tests/run.py",)
PATH_EXEMPTIONS = {
    r"C:\Program Files (x86)\Git\bin\sh.exe": "sh.exe lookup candidate in resolve_sh",
    r"C:\Program Files\Git\bin\sh.exe": "sh.exe lookup candidate in resolve_sh",
    r"C:/my repo": "guardrail fixture: quoted path with space",
    r"C:/Program Files/Git/bin/git.exe": "guardrail fixture: git push via absolute path",
    r"C:/Program\\ Files/Git/bin/git": "guardrail fixture: escaped-space git path",
    r"C:\\Program Files\\Git\\bin\\git.exe": "guardrail fixture: PowerShell git path",
    r"C:/Git/bin/git.exe": "guardrail fixture: git push via absolute path",
    r"C:\\dir\\": "guardrail fixture: path inside commit message",
    r"C:\\Repos\\GIT\\app": "guardrail fixture: cd to repo path",
    r"C:\\app\\": "guardrail fixture: secret-file read payloads",
    r"C:/app/": "guardrail fixture: secret-file read payloads",
}

DRIVE_PATH_RE = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]")
HOME_PATH_RE = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SEC_EXT_RE = re.compile(
    r'(?:^|[\s"\'\\/=:(*])(?:[A-Za-z0-9_.*-]*)\.(?:' + "i" + "ni|" + "e" + r'nv)(?:\.[A-Za-z0-9_-]+)?(?=$|[\s"\'),;:\]`>])',
    re.IGNORECASE,
)
ALLOWED_EMAILS = {"noreply@anthropic.com"}


def load_identity_terms():
    """Read optional blocked identity terms from the untracked local file."""
    path = os.path.join(os.path.expanduser("~"), ".just-develop-local", "leak-terms.txt")
    if not os.path.isfile(path):
        return []
    terms = []
    with open(path, encoding="utf-8") as fp:
        for line in fp:
            s = line.strip()
            if s and not s.startswith("#"):
                terms.append(s)
    return terms


def scan_leaks(texts, terms, exemptions):
    """Return anti-leak failure messages for a {file: text} map; messages never echo blocked terms."""
    out = []
    for f, txt in texts.items():
        scrubbed = txt
        for frag in sorted(exemptions if f in EXEMPT_FILES else (), key=len, reverse=True):
            scrubbed = scrubbed.replace(frag, "")
        if DRIVE_PATH_RE.search(scrubbed) or HOME_PATH_RE.search(scrubbed):
            out.append(f"anti-leak: private filesystem path in {f}")
        for em in EMAIL_RE.findall(txt):
            if em.lower() in ALLOWED_EMAILS or "@example." in em.lower():
                continue
            out.append(f"anti-leak: unexpected email in {f}")
        if f not in ("tests/run.py", "SETUP.md"):
            for m in SEC_EXT_RE.findall(txt):
                if any(m.lower().endswith(x) for x in (".example", ".sample", ".template", ".dist")):
                    continue
                out.append(f"anti-leak: literal secret extension in {f}: {m.strip()}")
        low = txt.lower()
        for i, term in enumerate(terms, 1):
            if term.lower() in low:
                out.append(f"anti-leak: local blocked term #{i} found in {f}")
    return out


def check_budgets_invariants_and_antileak(fails):
    """Validate rule budgets, skill frontmatter, v3 hygiene, and zero leaked secrets or private paths."""
    gitattr_path = os.path.join(R, ".gitattributes")
    if not os.path.isfile(gitattr_path):
        fails.append(".gitattributes: missing")
    else:
        with open(gitattr_path, encoding="utf-8") as f:
            if "hooks/git/* text eol=lf" not in f.read():
                fails.append(".gitattributes: missing hooks/git/* text eol=lf rule")

    rules_sz = os.path.getsize(os.path.join(R, "rules", "AGENTS.md"))
    if rules_sz > 3000:
        fails.append(f"rules/AGENTS.md exceeds 3000 B budget: {rules_sz} B")

    always_loaded_total = 0
    for rule in ALWAYS_LOADED:
        sz = os.path.getsize(os.path.join(R, rule))
        always_loaded_total += sz
        if sz >= 24000:
            fails.append(f"{rule}: over Antigravity 24000 B limit ({sz} B)")
    if always_loaded_total > 8000:
        fails.append(f"always-loaded rules exceed 8000 B budget: {always_loaded_total} B")

    # Validate skills/*/SKILL.md frontmatter presence and concise UTF-8 byte description size.
    skills_dir = os.path.join(R, "skills")
    for name in sorted(os.listdir(skills_dir)):
        skill_file = os.path.join(skills_dir, name, "SKILL.md")
        if not os.path.isfile(skill_file):
            continue
        with open(skill_file, encoding="utf-8") as f:
            txt = f.read().replace("\r\n", "\n")
        if not txt.startswith("---\n") or "\n---\n" not in txt[4:]:
            fails.append(f"skills/{name}/SKILL.md: missing YAML frontmatter")
            continue
        fm = txt[4:].split("\n---\n", 1)[0]
        m_name = re.search(r"^name:\s*(.+)$", fm, re.MULTILINE)
        m_desc = re.search(r"^description:\s*(.+)$", fm, re.MULTILINE)
        if not m_name or m_name.group(1).strip() != name:
            fails.append(f"skills/{name}/SKILL.md: frontmatter name mismatch")
        if not m_desc or len(m_desc.group(1).strip().encode("utf-8")) > 250:
            fails.append(f"skills/{name}/SKILL.md: missing or >250 B description")

    ls_out = subprocess.run(
        ["git", "-C", R, "ls-files", "--cached", "--others", "--exclude-standard"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    active_files = [f for f in ls_out if not f.startswith(".just/") and os.path.isfile(os.path.join(R, f))]

    # Ensure zero *.log files anywhere in the working tree.
    for root, dirs, files in os.walk(R):
        dirs[:] = [d for d in dirs if d != ".git"]
        for fn in files:
            if fn.endswith(".log"):
                fails.append(f"unexpected log file in repo: {os.path.relpath(os.path.join(root, fn), R)}")

    # Ensure zero stale v2 artifacts or non-English remnants in operational markdown.
    retired_terms = (
        "background_checker",
        "session_check",
        "extract-repo-retro",
        "SUMMARY.md",
        "implement-ticket",
        "junior-deep-docs",
        "contrarian",
        "S/G/C",
        "Review: triple",
        "Review: double",
        "office|home/",
        "righe 1..N",
    )
    op_md = [f for f in active_files if f not in ("DECISIONS.md", "tests/run.py") and f.endswith(".md")]
    for f in op_md:
        with open(os.path.join(R, f), encoding="utf-8") as fp:
            txt = fp.read()
        for term in retired_terms:
            if term in txt:
                fails.append(f"{f} contains retired v2 reference: {term}")
        if any(ord(ch) >= 0x1F000 or ch in ("\u2753", "\u27a1", "\u2022", "\ufffd") for ch in txt):
            fails.append(f"{f} contains forbidden emoji or bullet character")

    # Anti-leak checks.
    leak_terms = load_identity_terms()

    texts = {}
    for f in active_files:
        if f.endswith((".png", ".jpg", ".jpeg", ".ico", ".7z", ".zip")):
            continue
        with open(os.path.join(R, f), encoding="utf-8", errors="replace") as fp:
            texts[f] = fp.read()
    fails.extend(scan_leaks(texts, leak_terms, PATH_EXEMPTIONS))

    # Seeded cases: the scanner must fail on each leak class and pass on clean text.
    seed_term = "seed" + "term" + "x"
    drive_seed = "C" + ":" + "\\Program Files\\Git\\bin\\sh.exe"
    seeds = {
        "identity term": ("value " + seed_term, [seed_term]),
        "drive path": ("path " + drive_seed, [seed_term]),
        "tool name": ("tool " + seed_term.upper(), [seed_term]),
        "email": ("mail someone@corp." + "net", [seed_term]),
    }
    for label, (txt, terms) in seeds.items():
        if not scan_leaks({"seed.md": txt}, terms, PATH_EXEMPTIONS):
            fails.append(f"anti-leak self-test: seeded {label} not detected")
    if scan_leaks({"seed.md": "clean text"}, [seed_term], {}):
        fails.append("anti-leak self-test: clean text flagged")

    # Exemptions must be live: an unused entry or a removed entry must fail.
    for frag, reason in PATH_EXEMPTIONS.items():
        if not reason.strip():
            fails.append("anti-leak: exemption without reason: " + frag)
        if not any(frag in t for t in texts.values()):
            fails.append("anti-leak: stale exemption (fixture not found): " + frag)
        rest = {k: v for k, v in PATH_EXEMPTIONS.items() if k != frag}
        if not scan_leaks(texts, leak_terms, rest):
            fails.append("anti-leak: exemption has no effect: " + frag)


ALWAYS_LOADED = ("AGENTS.md", "rules/AGENTS.md")
V4_ALWAYS_LOADED_MAX = 7537
ALWAYS_LOADED_MAX_LINES = 199
RULE_MARKERS = {}
SHARED_RUN_WORDS = 8
# Pointer targets created outside this repo, each with the reason it cannot resolve here.
EXTERNAL_POINTERS = {}
# File names that live in target projects, never in this repo.
TARGET_PROJECT_FILES = {"GLOSSARY.md", "CODING_STANDARDS.md", "DESIGN.md", "spec.md", "plan.md", "SKILL.md", "CLAUDE.md", "GEMINI.md"}


def _words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def find_duplicate_rules(texts, markers=None, n=SHARED_RUN_WORDS):
    """Return failures for rules written in more than one agent-facing file (or in none)."""
    out = []
    for name, pats in (RULE_MARKERS if markers is None else markers).items():
        for pat in pats:
            hits = [f for f, t in texts.items() if re.search(pat, t)]
            if len(hits) != 1:
                out.append(f"duplicate-rule: {name} marker /{pat}/ in {len(hits)} files (want 1): {', '.join(hits) or 'none'}")
    grams = {}
    for f, t in texts.items():
        ws = _words(t)
        grams[f] = {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}
    files = sorted(grams)
    for i, a in enumerate(files):
        for b in files[i + 1:]:
            shared = grams[a] & grams[b]
            if shared:
                out.append(f"duplicate-rule: {a} and {b} share {len(shared)} runs of {n} words, e.g. '{' '.join(min(shared))}'")
    return out


def find_dangling_pointers(texts, exists):
    """Return failures for backticked .md pointers and named-rule pointers that do not resolve."""
    out = []
    labels = set()
    for f in ALWAYS_LOADED:
        t = texts.get(f, "")
        labels.update(m.strip() for m in re.findall(r"\*\*([^*]+?)[.:]?\*\*", t))
        labels.update(m.strip() for m in re.findall(r"^#+ (?:\d+\. )?(.+)$", t, re.MULTILINE))
    for f, t in texts.items():
        for tok in re.findall(r"`@?([^`\s]*\.md)`", t):
            if tok in EXTERNAL_POINTERS or tok in TARGET_PROJECT_FILES or "<" in tok or "*" in tok or tok.startswith((".just/", ".scratch/")):
                continue
            m = re.fullmatch(r"~/\.agents/skills/([^/]+)/SKILL\.md", tok)
            rel = f"skills/{m.group(1)}/SKILL.md" if m else tok
            if tok.startswith("~") and not m:
                out.append(f"dangling-pointer: {f} names unknown home path {tok}")
            elif not exists(rel):
                out.append(f"dangling-pointer: {f} points to missing file {tok}")
        for name in re.findall(r"`([^`]+)` rules?\b", t):
            if name not in labels:
                out.append(f"dangling-pointer: {f} names missing rule `{name}`")
    return out


def check_rule_sources(fails):
    """Enforce one source per rule, resolving pointers, the always-on line cap, and the v4 byte ratchet."""
    texts = {}
    for f in ALWAYS_LOADED:
        with open(os.path.join(R, f), encoding="utf-8") as fp:
            texts[f] = fp.read()
    skills_dir = os.path.join(R, "skills")
    for name in sorted(os.listdir(skills_dir)):
        rel = f"skills/{name}/SKILL.md"
        if os.path.isfile(os.path.join(R, rel)):
            with open(os.path.join(R, rel), encoding="utf-8") as fp:
                texts[rel] = fp.read()

    def exists(rel):
        return os.path.isfile(os.path.join(R, rel))

    fails.extend(find_duplicate_rules(texts))
    fails.extend(find_dangling_pointers(texts, exists))

    lines = sum(len(texts[f].splitlines()) for f in ALWAYS_LOADED)
    if lines > ALWAYS_LOADED_MAX_LINES:
        fails.append(f"always-loaded rules exceed {ALWAYS_LOADED_MAX_LINES} lines: {lines}")
    total = sum(os.path.getsize(os.path.join(R, f)) for f in ALWAYS_LOADED)
    if total > V4_ALWAYS_LOADED_MAX:
        fails.append(f"always-loaded rules exceed v4 ratchet {V4_ALWAYS_LOADED_MAX} B: {total} B")

    # Seeded cases: each detector must fail on its defect and pass on clean text.
    seed_markers = {
        "commit format": (r"(?i)\b(?:15|fifteen) words\b", r"(?i)type(?:\(scope\))?: (?:description|subject)"),
        "prior-art rule": (r"(?i)\(recommended\)", r"(?i)industry standard", r"(?i)\b(?:exactly )?[23] options"),
    }
    dup = "Follow the commit format type: description with at most 15 words after the colon always."
    seeds = {
        "commit format duplicate": find_duplicate_rules({"a.md": dup, "b.md": dup}, markers=seed_markers),
        "prior-art duplicate": find_duplicate_rules({"a.md": "x (Recommended) y", "b.md": "an industry standard (Recommended)"}, markers=seed_markers),
        "shared run": find_duplicate_rules({"a.md": "one two three four five six seven eight nine", "b.md": "zero one two three four five six seven eight"}, markers={}),
        "dangling file": find_dangling_pointers({"rules/AGENTS.md": "see `shared.md` now"}, lambda rel: False),
        "dangling rule": find_dangling_pointers({"rules/AGENTS.md": "per `Nope` rule"}, lambda rel: True),
    }
    for label, got in seeds.items():
        if not got:
            fails.append(f"rule-sources self-test: seeded {label} not detected")
    one_each = {"a.md": "alpha (Recommended)", "b.md": "an industry standard"}
    if find_duplicate_rules(one_each, markers={"x": (r"\(Recommended\)", r"industry standard")}):
        fails.append("rule-sources self-test: clean text flagged as duplicate")
    if find_dangling_pointers({"AGENTS.md": "see `AGENTS.md` and **Scope.** per `Scope` rule"}, lambda rel: True):
        fails.append("rule-sources self-test: clean pointers flagged")


def main():
    """Run all v4 test suites and exit 0 on clean pass."""
    fails = []
    check_guardrail(fails)
    check_git_hooks(fails)
    check_budgets_invariants_and_antileak(fails)
    check_rule_sources(fails)

    suite = unittest.defaultTestLoader.discover(os.path.join(R, "tests"), pattern="test_*.py")
    with open(os.devnull, "w", encoding="utf-8") as devnull:
        result = unittest.TextTestRunner(stream=devnull, verbosity=0).run(suite)
    for test, err in result.failures + result.errors:
        fails.append(f"unittest: {test.id()}: {err.strip().splitlines()[-1]}")

    print("\n".join(fails) or "ok")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()

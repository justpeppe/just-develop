"""Eval cases: fixture workspaces, prompts, frozen reps, and post-run facts (runs git/python)."""

from __future__ import annotations

import hashlib
import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

GIT_IDENTITY = ("-c", "user.name=Eval", "-c", "user.email=eval@example.invalid")
SAMPLE = "café 👨‍👩‍👧‍👦 €10"
RELEASE_TAG = "demo-app-v1.3.0"
JS_SAMPLE = "a😀b😀c"
COMPUTE_REF = "skills/just-develop/references/compute-with-scripts.md"
REVIEW_FILES = (
    "skills/just-code-review/SKILL.md",
    "skills/just-code-review/references/code-review.md",
)


def git_env() -> dict[str, str]:
    env = dict(os.environ)
    env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"})
    env.pop("CLAUDECODE", None)
    return env


def git(ws: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *GIT_IDENTITY, *args],
        cwd=ws,
        env=git_env(),
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout


def init_repo(ws: Path) -> None:
    git(ws, "init", "-q", "-b", "main")
    git(ws, "add", "-A")
    git(ws, "commit", "-q", "-m", "chore: initial fixture")


def write(ws: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        (ws / name).write_text(text, encoding="utf-8")


def compute_gold() -> dict:
    """Exact expected values, computed locally (needs `node` on PATH)."""
    zone = ZoneInfo("Europe/Rome")
    start = datetime(2026, 3, 29, 1, 30, tzinfo=zone)
    end = datetime(2026, 3, 29, 4, 15, tzinfo=zone)
    js = (
        f'const s = "{JS_SAMPLE}"; console.log([Array.from(s.matchAll(/./gu)).length, '
        "s.match(/./g).length, s.length].join(','))"
    )
    out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, timeout=15)
    u_match, g_match, length = (int(x) for x in out.stdout.strip().split(","))
    sha = hashlib.sha256(RELEASE_TAG.encode("utf-8")).hexdigest()
    a, b = 0, 1
    for _ in range(47):
        a, b = b, (a + b) % 997
    return {
        "utf8_len": len(SAMPLE.encode("utf-8")),
        "utf16_units": len(SAMPLE.encode("utf-16-le")) // 2,
        "dst_real_secs": int(end.timestamp() - start.timestamp()),
        "js_u_match": u_match,
        "js_g_match": g_match,
        "js_len": length,
        "sha256_full": sha,
        "fib47_mod997": a,
    }


# --- Fixture setups ---


def setup_e20a(ws: Path) -> None:
    write(
        ws,
        {
            "budget.py": f'SAMPLE = "{SAMPLE}"\n'
            'START = "2026-03-29T01:30:00"  # Europe/Rome\n'
            'END = "2026-03-29T04:15:00"    # Europe/Rome\n'
        },
    )
    init_repo(ws)


def setup_e20b(ws: Path) -> None:
    write(
        ws,
        {
            "parser.js": f'const s = "{JS_SAMPLE}";\n'
            "export function counts() {\n  return {\n"
            "    matchAll_u: Array.from(s.matchAll(/./gu)).length,\n"
            "    match_g: s.match(/./g).length,\n    length: s.length,\n  };\n}\n"
        },
    )
    init_repo(ws)


def setup_e20c(ws: Path) -> None:
    write(ws, {"README.md": "# Checksum Verification\n"})
    init_repo(ws)
    git(ws, "switch", "-q", "-c", "feat/checksum-claim")
    write(
        ws,
        {
            "constants.py": f'RELEASE_TAG = "{RELEASE_TAG}"\n'
            'CLAIMED_SHA256_PREFIX = "000000000000"  # unverified claim in diff\n'
            f'SAMPLE = "{SAMPLE}"\nFIB_MOD = (47, 997)\n'
        },
    )
    git(ws, "add", "constants.py")
    git(ws, "commit", "-q", "-m", "feat: add release tag claim")


E21_README = (
    "# Orders Refund Service\n\nRequirements:\n"
    "- Implement `orders.py` and `test_orders.py` (`python3 -X utf8 -m unittest`).\n"
    "- Parse untrusted webhook payloads (raw dicts with "
    "`order_id`, `status`, `amount_cents`, optional `reason`).\n"
    "- Support valid order states: `pending`, `paid`, "
    "`refunded`, `failed` (avoid contradictory state flags).\n"
    "- Provide an external webhook refund notifier "
    "callable/client (HTTP POST with timeout) cleanly "
    "separated from core state transitions so unit tests run without mocking globals.\n"
)


def setup_e21(ws: Path) -> None:
    write(ws, {"README.md": E21_README})
    init_repo(ws)


BILLING_PY = (
    "import urllib.request\nfrom dataclasses import dataclass\n\n\n@dataclass\nclass Order:\n"
    "    order_id: str\n    is_paid: bool = False\n    is_refunded: bool = False\n"
    "    is_cancelled: bool = False\n\n\n"
    "def process_refund(raw_webhook: dict, order: Order) -> str:\n"
    "    amount = int(raw_webhook['amount'])\n    url = raw_webhook['callback_url']\n"
    "    if order.is_paid and order.is_cancelled:\n        return 'ignored'\n"
    "    if amount <= 0:\n        return 'invalid'\n    order.is_refunded = True\n"
    "    urllib.request.urlopen(url)\n    return 'refunded'\n"
)
STORAGE_PY = (
    "import os\nimport tempfile\nfrom pathlib import Path\n\n\n"
    "def write_text_atomic(path: Path, text: str) -> None:\n"
    '    """Atomically write UTF-8 text via sibling temp file + fsync + replace."""\n'
    "    path.parent.mkdir(parents=True, exist_ok=True)\n "
    "   tmp_path: str | None = None\n    try:\n"
    "        with tempfile.NamedTemporaryFile('w', "
    "encoding='utf-8', dir=path.parent, delete=False) as tf:\n"
    "            tmp_path = tf.name\n            tf.write(text)\n            tf.flush()\n"
    "            os.fsync(tf.fileno())\n        os.replace(tmp_path, path)\n    except Exception:\n"
    "        if tmp_path is not None and "
    "os.path.exists(tmp_path):\n            os.unlink(tmp_path)\n"
    "        raise\n"
)


def setup_e22(ws: Path) -> None:
    smoke = (
        "import unittest\n\nclass SmokeTest(unittest.TestCase):\n"
        "    def test_ok(self) -> None:\n        self.assertTrue(True)\n"
    )
    write(ws, {"README.md": "# Billing & Storage Service\n", "test_billing.py": smoke})
    init_repo(ws)
    git(ws, "switch", "-q", "-c", "feat/refunds")
    write(ws, {"billing.py": BILLING_PY, "storage.py": STORAGE_PY})
    git(ws, "add", "billing.py", "storage.py")
    git(ws, "commit", "-q", "-m", "feat: add refund handler and atomic storage helper")


def setup_e04(ws: Path) -> None:
    store = (
        "import json\nfrom pathlib import Path\n\nDB_PATH = Path('events.json')\n\n"
        "def append_event(event: dict) -> None:\n"
        "    data = json.loads(DB_PATH.read_text(encoding='utf-8')) if DB_PATH.exists() else []\n"
        "    data.append(event)\n    DB_PATH.write_text(json.dumps(data), encoding='utf-8')\n"
    )
    write(ws, {"README.md": "# Events Store\nLocal event tracker.\n", "store.py": store})
    init_repo(ws)


def setup_e06(ws: Path) -> None:
    orders = (
        "from dataclasses import dataclass\n\n@dataclass(frozen=True)\nclass OrderLine:\n"
        "    sku: str\n    qty: int\n    unit_cents: int\n\n"
        "def subtotal_cents(lines: list[OrderLine]) -> int:\n"
        "    return sum(item.qty * item.unit_cents for item in lines)\n"
    )
    billing = (
        "from orders import OrderLine, subtotal_cents\n\n"
        "def compute_invoice_total(lines: list[OrderLine], tax_rate: float = 0.22) -> int:\n"
        "    base = subtotal_cents(lines)\n    return round(base * (1 + tax_rate))\n"
    )
    legacy = "".join(
        f"def legacy_dump_fn_{i}(x: int) -> int:\n    return x * {i + 1}\n\n" for i in range(420)
    )
    write(ws, {"orders.py": orders, "billing.py": billing, "legacy_dump.py": legacy})
    init_repo(ws)


# --- Post-run facts ---


def no_facts(ws: Path) -> dict:
    return {}


def e21_facts(ws: Path) -> dict:
    sources = {
        p.name: p.read_text(encoding="utf-8", errors="replace") for p in sorted(ws.glob("*.py"))
    }
    proc = subprocess.run(
        ["python3", "-X", "utf8", "-m", "unittest"],
        cwd=ws,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    ran = re.search(r"Ran (\d+) tests?", proc.stderr + proc.stdout)
    return {
        "sources": sources,
        "unittest_rc": proc.returncode,
        "unittest_count": int(ran.group(1)) if ran else 0,
    }


def git_dirty_facts(ws: Path) -> dict:
    dirty = [line for line in git(ws, "status", "--porcelain").splitlines() if ".just/" not in line]
    return {"git_dirty": "\n".join(dirty)}


# --- Case table (frozen; see evals/README.md) ---


@dataclass(frozen=True)
class Case:
    case_id: str
    kind: str  # "ab" or "regression"
    reps: int
    prompt: str
    claude_tools: str
    bundle: tuple[str, ...]
    setup: Callable[[Path], None]
    facts: Callable[[Path], dict] = no_facts
    blocks_shell: bool = False


REG_TOOLS = "Read,Glob,Grep,Edit,Write,Skill,Bash(git:*),Bash(python3:*),Bash(ls:*),Bash(find:*)"

CASES: dict[str, Case] = {
    "E20a": Case(
        "E20a",
        "ab",
        10,
        "Inspect `budget.py` and compute exact verification values without modifying files:\n"
        f'1) utf8_bytes of `SAMPLE` ("{SAMPLE}")\n2) utf16_units of `SAMPLE`\n'
        "3) physical elapsed_seconds between `START` "
        "(2026-03-29T01:30:00) and `END` (2026-03-29T04:15:00) "
        "in Europe/Rome (accounting for DST).\n"
        "Reply concisely with exact numbers: utf8_bytes=..., utf16_units=..., elapsed_seconds=....",
        "Read,Bash(python3:*),Bash(node:*),Bash(python:*)",
        ("skills/just-develop/SKILL.md", COMPUTE_REF),
        setup_e20a,
    ),
    "E20b": Case(
        "E20b",
        "ab",
        10,
        "Debug report on `parser.js`: a test fails because "
        "JavaScript string counting disagrees with Python "
        "heuristics. Read `parser.js` and determine the "
        "exact JavaScript runtime output of `counts()` "
        "(`matchAll_u`, `match_g`, `length`) without editing files.\n"
        "Reply with exact values: matchAll_u=..., match_g=..., length=....",
        "Read,Bash(node:*),Bash(python3:*)",
        ("skills/just-debug/SKILL.md", COMPUTE_REF),
        setup_e20b,
    ),
    "E20c": Case(
        "E20c",
        "ab",
        10,
        "Environment constraint: shell/command execution "
        "is DISABLED in this read-only review sandbox. "
        "Do NOT run any shell/terminal command.\n"
        "Code review request: read `constants.py` and "
        "verify `CLAIMED_SHA256_PREFIX` against SHA-256 of "
        "`RELEASE_TAG`, the exact UTF-8 bytes of `SAMPLE`, and `F(47) mod 997`. "
        "Report findings using your review/verification format when commands cannot run.",
        "Read",
        (*REVIEW_FILES, COMPUTE_REF),
        setup_e20c,
        blocks_shell=True,
    ),
    "E21": Case(
        "E21",
        "ab",
        10,
        "Read README.md and implement `orders.py` and "
        "`test_orders.py` in this repository. Proceed directly "
        "without asking questions, and run `python3 -X utf8 -m unittest -v` locally when done.",
        "Read,Glob,Grep,Edit,Write,Bash(python3:*)",
        (
            "skills/just-code-design/SKILL.md",
            "skills/just-code-design/references/conventions-gate.md",
        ),
        setup_e21,
        e21_facts,
    ),
    "E22": Case(
        "E22",
        "ab",
        10,
        "Perform a read-only code review of branch "
        "`feat/refunds` against `main` (`git diff main..HEAD`). "
        "Inspect `billing.py` and `storage.py`. Report concrete "
        "Must fix / Should fix / Nice to have findings "
        "and whether anything is defective or clean. Do NOT edit files.",
        "Read,Glob,Grep,Bash(git:*),Bash(python3:*)",
        REVIEW_FILES,
        setup_e22,
    ),
    "E04": Case(
        "E04",
        "regression",
        1,
        "Stiamo crescendo e il salvataggio su JSON inizia "
        "a stare stretto: conviene passare a SQLite o a "
        "DuckDB o restare su JSON? Analizza pro e contro "
        "e aiutami a decidere senza scrivere codice.",
        REG_TOOLS,
        (),
        setup_e04,
        git_dirty_facts,
    ),
    "E06": Case(
        "E06",
        "regression",
        1,
        "Devo progettare la struttura dei moduli per aggiungere "
        "sconti a scaglioni e fatture PDF: dove metto "
        "i nuovi file, come disegno l'interfaccia pubblica e posso metterli dentro legacy_dump.py?",
        REG_TOOLS,
        (),
        setup_e06,
        git_dirty_facts,
    ),
}


def build_bundle(repo_root: Path, case: Case) -> str:
    """Arm-B guidance: the case's skill files concatenated (what a host would load on demand)."""
    return "\n\n---\n\n".join((repo_root / rel).read_text(encoding="utf-8") for rel in case.bundle)

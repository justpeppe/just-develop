"""Run the repository unittest suite with imports rooted at the repo."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))


def main() -> int:
    """Discover and run every test module next to this file."""
    start_dir = Path(__file__).resolve().parent
    suite = unittest.defaultTestLoader.discover(str(start_dir), pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())

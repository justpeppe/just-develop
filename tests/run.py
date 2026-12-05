"""Standard unittest discovery entrypoint for just-develop."""

import sys
import unittest
from pathlib import Path


def main() -> None:
    tests_dir = Path(__file__).resolve().parent
    # Isolated mode (-I) omits script directories from sys.path.
    if str(tests_dir) not in sys.path:
        sys.path.insert(0, str(tests_dir))
    argv = [
        sys.argv[0],
        "discover",
        "-s",
        str(tests_dir),
        "-t",
        str(tests_dir),
        "-v",
        *sys.argv[1:],
    ]
    unittest.main(module=None, argv=argv)


if __name__ == "__main__":
    main()

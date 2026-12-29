"""Run the repository's offline unit tests without installing the project."""
from pathlib import Path
import sys
import unittest

if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    sys.path.insert(0, str(root / "plugins" / "musepilot" / "scripts"))
    suite = unittest.defaultTestLoader.discover(str(root / "tests"))
    if suite.countTestCases() == 0:
        raise RuntimeError("No tests found")
    raise SystemExit(not unittest.TextTestRunner(verbosity=1).run(suite).wasSuccessful())

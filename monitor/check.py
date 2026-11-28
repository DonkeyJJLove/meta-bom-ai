"""Run the local acceptance suite; imports the wheel when launched with --installed."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if "--installed" not in sys.argv:
    sys.path.insert(0, str(ROOT / "src"))
tests = unittest.defaultTestLoader.discover(str(ROOT / "tests"))
if not tests.countTestCases():
    raise SystemExit("Brak testów odbiorczych.")
result = unittest.TextTestRunner(verbosity=2).run(tests)
raise SystemExit(0 if result.wasSuccessful() else 1)

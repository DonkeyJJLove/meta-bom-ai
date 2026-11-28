"""Run the operator interface from an unpacked release, without installation."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from metabom_monitor.cli import main

if __name__ == "__main__":
    raise SystemExit(main())

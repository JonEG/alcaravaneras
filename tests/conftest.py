"""Shared pytest configuration.

Adds the scripts/ directory to sys.path so that test modules can import
the scripts as regular Python modules without package boilerplate.
"""

import sys
from pathlib import Path

# Make the scripts directory importable so patch targets resolve correctly.
scripts_dir = str(Path(__file__).resolve().parents[1] / "scripts")
if scripts_dir not in sys.path:
    sys.path.insert(0, scripts_dir)

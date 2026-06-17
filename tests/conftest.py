"""
Pytest configuration for open-source-adapter tests.

Adds scripts/ to sys.path so tests can import modules directly.
"""

import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

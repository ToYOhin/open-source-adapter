"""
Pytest configuration for open-source-adapter tests.

Adds scripts/ to sys.path so tests can import modules directly.
"""

import sys
import socket
from pathlib import Path

import pytest

SCRIPTS_DIR = Path(__file__).parent.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))


@pytest.fixture(autouse=True)
def isolated_cache_and_network(tmp_path, monkeypatch):
    import oss_cache
    monkeypatch.setattr(oss_cache, "CACHE_DIR", tmp_path / "oss-cache")

    def denied_connection(*args, **kwargs):
        raise AssertionError("Unit tests must mock network access")

    monkeypatch.setattr(socket, "create_connection", denied_connection)

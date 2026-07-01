import os
import json
from pathlib import Path

import pytest

from oss_platform import resolve_token, reset_api_stats, API_STATS


class TestResolveToken:
    def test_cli_token_priority(self):
        assert resolve_token("github", cli_token="ghp_cli") == "ghp_cli"

    def test_env_token_github(self, monkeypatch):
        monkeypatch.setenv("GITHUB_TOKEN", "ghp_env")
        assert resolve_token("github") == "ghp_env"

    def test_env_token_gitlab(self, monkeypatch):
        monkeypatch.setenv("GITLAB_TOKEN", "glt_env")
        assert resolve_token("gitlab") == "glt_env"

    def test_config_token(self, tmp_path, monkeypatch):
        config_dir = tmp_path / ".oss-adapter"
        config_dir.mkdir()
        config_file = config_dir / "config.json"
        config_file.write_text(json.dumps({"github_token": "ghp_cfg"}), encoding="utf-8")
        monkeypatch.setattr(Path, "home", lambda: tmp_path)
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        assert resolve_token("github") == "ghp_cfg"

    def test_no_token(self, monkeypatch):
        monkeypatch.delenv("GITHUB_TOKEN", raising=False)
        monkeypatch.delenv("GITLAB_TOKEN", raising=False)
        assert resolve_token("github") is None


class TestApiStats:
    def test_reset_api_stats(self):
        API_STATS["requests"] = 5
        API_STATS["cache_hits"] = 3
        API_STATS["errors"] = 1
        reset_api_stats()
        assert API_STATS == {"requests": 0, "cache_hits": 0, "errors": 0}

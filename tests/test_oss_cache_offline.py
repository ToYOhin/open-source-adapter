import json
from pathlib import Path

import pytest

from oss_cache import get_offline, set as cache_set, get as cache_get, CACHE_DIR


class TestGetOffline:
    def test_offline_hit(self, tmp_path, monkeypatch):
        monkeypatch.setattr("oss_cache.CACHE_DIR", tmp_path)
        cache_set("key1", {"data": 42})
        result = get_offline("key1")
        assert result == {"data": 42}

    def test_offline_miss(self, tmp_path, monkeypatch):
        monkeypatch.setattr("oss_cache.CACHE_DIR", tmp_path)
        result = get_offline("nonexistent")
        assert result is None

    def test_offline_ignores_ttl(self, tmp_path, monkeypatch):
        monkeypatch.setattr("oss_cache.CACHE_DIR", tmp_path)
        cache_set("key1", {"data": 42})
        # Manually set cached_at to long ago
        files = list(tmp_path.glob("*.json"))
        assert len(files) == 1
        with open(files[0], "r", encoding="utf-8") as f:
            entry = json.load(f)
        entry["cached_at"] = "2020-01-01T00:00:00+00:00"
        with open(files[0], "w", encoding="utf-8") as f:
            json.dump(entry, f)
        # Normal get would miss due to TTL
        assert cache_get("key1", ttl=3600) is None
        # get_offline should still hit
        assert get_offline("key1") == {"data": 42}

"""
Tests for oss_cache.py disk cache module.

Covers:
- get/set round-trip
- TTL expiration
- clear()
- stats()
- Non-existent key returns None
- Corrupted cache file handling
"""

import json
import time
from pathlib import Path

import pytest
from oss_cache import get, set, clear, stats, _cache_path, CACHE_DIR, DEFAULT_TTL_SECONDS


class TestCacheRoundTrip:
    """Basic get/set behaviour."""

    def test_set_then_get(self):
        clear()
        set("test/key", {"foo": "bar"})
        result = get("test/key")
        assert result == {"foo": "bar"}

    def test_get_missing_returns_none(self):
        clear()
        assert get("nonexistent/key") is None

    def test_overwrite_existing(self):
        clear()
        set("same/key", 1)
        set("same/key", 2)
        assert get("same/key") == 2

    def test_different_keys_isolate(self):
        clear()
        set("a", 1)
        set("b", 2)
        assert get("a") == 1
        assert get("b") == 2

    def test_various_data_types(self):
        clear()
        set("dict", {"a": 1})
        set("list", [1, 2, 3])
        set("str", "hello")
        set("int", 42)
        set("bool", True)
        set("null", None)
        assert get("dict") == {"a": 1}
        assert get("list") == [1, 2, 3]
        assert get("str") == "hello"
        assert get("int") == 42
        assert get("bool") is True
        assert get("null") is None


class TestCacheTTL:
    """Time-to-live expiration."""

    def test_expired_entry_returns_none(self):
        clear()
        set("expire/me", "data")
        # Force expiry by using negative TTL
        assert get("expire/me", ttl=-1) is None

    def test_fresh_entry_within_ttl(self):
        clear()
        set("fresh", "data")
        assert get("fresh", ttl=DEFAULT_TTL_SECONDS) == "data"

    def test_zero_ttl_immediately_expired(self):
        clear()
        set("zero", "data")
        assert get("zero", ttl=0) is None


class TestCacheClear:
    """Clear all entries."""

    def test_clear_removes_all(self):
        set("x", 1)
        set("y", 2)
        removed = clear()
        assert removed >= 2
        assert get("x") is None
        assert get("y") is None

    def test_clear_empty_cache(self):
        clear()
        removed = clear()
        assert removed == 0


class TestCacheStats:
    """Statistics reporting."""

    def test_stats_after_insert(self):
        clear()
        set("stat/a", "a")
        set("stat/b", "b")
        s = stats()
        assert s["entries"] == 2
        assert s["size_bytes"] > 0

    def test_stats_empty(self):
        clear()
        s = stats()
        assert s["entries"] == 0
        assert s["size_bytes"] == 0


class TestCacheCorruption:
    """Graceful handling of bad cache files."""

    def test_corrupted_json_returns_none(self):
        clear()
        key = "bad/json"
        path = _cache_path(key)
        path.write_text("not json", encoding="utf-8")
        assert get(key) is None

    def test_missing_cached_at_returns_none(self):
        clear()
        key = "no/date"
        path = _cache_path(key)
        path.write_text(json.dumps({"data": "ok"}), encoding="utf-8")
        assert get(key) is None

    def test_invalid_cached_at_returns_none(self):
        clear()
        key = "bad/date"
        path = _cache_path(key)
        path.write_text(json.dumps({"data": "ok", "cached_at": "not-a-date"}), encoding="utf-8")
        assert get(key) is None

    def test_cache_path_uses_sha256_prefix(self):
        path = _cache_path("some/key")
        assert path.name.endswith(".json")
        assert len(path.stem) == 16

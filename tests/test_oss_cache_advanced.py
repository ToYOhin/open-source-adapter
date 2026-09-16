"""
Tests for oss_cache.py advanced features.
"""

import time
from pathlib import Path

import pytest
import oss_cache
from oss_cache import get, set, clear, get_with_fallback, prefetch, enforce_size_limit, CACHE_DIR, DEFAULT_TTL_SECONDS


class TestGetWithFallback:
    def test_cache_hit_no_fetch(self):
        clear()
        set("key1", "cached")
        calls = []
        def fetch():
            calls.append(1)
            return "fetched"
        result = get_with_fallback("key1", fetch)
        assert result == "cached"
        assert calls == []

    def test_cache_miss_fetches_and_caches(self):
        clear()
        calls = []
        def fetch():
            calls.append(1)
            return "fetched"
        result = get_with_fallback("key2", fetch)
        assert result == "fetched"
        assert calls == [1]
        # Second call should hit cache
        result2 = get_with_fallback("key2", fetch)
        assert result2 == "fetched"
        assert calls == [1]

    def test_fetch_none_not_cached(self):
        clear()
        def fetch():
            return None
        result = get_with_fallback("key3", fetch)
        assert result is None
        assert get("key3") is None


class TestPrefetch:
    def test_prefetch_missing_keys(self):
        clear()
        store = {"a": 1, "b": 2}
        def fetch_fn(key):
            return store.get(key)
        fetched = prefetch(["a", "b", "c"], fetch_fn)
        assert fetched == 2
        assert get("a") == 1
        assert get("b") == 2
        assert get("c") is None

    def test_prefetch_skips_existing(self):
        clear()
        set("x", 10)
        calls = []
        def fetch_fn(key):
            calls.append(key)
            return 99
        fetched = prefetch(["x", "y"], fetch_fn)
        assert fetched == 1
        assert get("x") == 10
        assert get("y") == 99
        assert calls == ["y"]


class TestEnforceSizeLimit:
    def test_no_removal_when_under_limit(self):
        clear()
        set("small", "data")
        removed = enforce_size_limit(max_bytes=1024 * 1024)
        assert removed == 0
        assert get("small") == "data"

    def test_lru_eviction_removes_oldest(self):
        clear()
        # Write three entries with increasing mtime
        for i, key in enumerate(["old", "mid", "new"]):
            set(key, {"data": "x" * 1000})
            # Ensure distinct mtimes
            path = next(p for p in oss_cache.CACHE_DIR.glob("*.json") if key in p.read_text(encoding="utf-8"))
            import os
            os.utime(path, (time.time() + i, time.time() + i))

        # Set a very low limit to force eviction
        removed = enforce_size_limit(max_bytes=1)
        assert removed >= 2
        # At least the oldest should be gone
        remaining = [get(k) for k in ["old", "mid", "new"]]
        assert remaining.count(None) >= 2

    def test_empty_cache_returns_zero(self):
        clear()
        removed = enforce_size_limit()
        assert removed == 0

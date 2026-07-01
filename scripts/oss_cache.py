#!/usr/bin/env python3
"""
oss_cache.py: 本地磁盘缓存模块，避免重复 GitHub API 调用。

- 缓存目录: ~/.cache/oss-eval/
- 格式: JSON，包含 cached_at (ISO) 和 data
- 默认 TTL: 24 小时
- 缓存键: API 路径的 SHA256 hex 前 16 位
"""

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CACHE_DIR = Path.home() / ".cache" / "oss-eval"
DEFAULT_TTL_SECONDS = 24 * 3600  # 24h
DEFAULT_TTL_REPO_INFO = 7 * 24 * 3600   # 7 days
DEFAULT_TTL_RELEASE = 7 * 24 * 3600     # 7 days
DEFAULT_TTL_SECURITY = 1 * 24 * 3600      # 1 day
DEFAULT_TTL_README = 30 * 24 * 3600       # 30 days
DEFAULT_TTL_REPO_INFO = 7 * 24 * 3600   # 7 days
DEFAULT_TTL_RELEASE = 7 * 24 * 3600     # 7 days
DEFAULT_TTL_SECURITY = 1 * 24 * 3600      # 1 day
DEFAULT_TTL_README = 30 * 24 * 3600       # 30 days


def _cache_path(key: str) -> Path:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    hashed = hashlib.sha256(key.encode()).hexdigest()[:16]
    return CACHE_DIR / f"{hashed}.json"


def get(key: str, ttl: int = DEFAULT_TTL_SECONDS) -> Any | None:
    """Read cached data if it exists and is not expired."""
    path = _cache_path(key)
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            entry = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None

    cached_at = entry.get("cached_at")
    if not cached_at:
        return None

    try:
        dt = datetime.fromisoformat(cached_at)
    except ValueError:
        return None

    age = (datetime.now(timezone.utc) - dt).total_seconds()
    if age > ttl:
        return None

    print(f"[CACHE] Hit: {key[:80]}...", file=sys.stderr)
    return entry.get("data")


def set(key: str, data: Any) -> None:
    """Write data to cache."""
    path = _cache_path(key)
    entry = {
        "cached_at": datetime.now(timezone.utc).isoformat(),
        "key": key,
        "data": data,
    }
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(entry, f, ensure_ascii=False, indent=2)
        enforce_size_limit()
    except OSError as e:
        print(f"[WARN] Cache write failed: {e}", file=sys.stderr)


def clear() -> int:
    """Remove all cached entries. Returns count removed."""
    if not CACHE_DIR.exists():
        return 0
    removed = 0
    for p in CACHE_DIR.glob("*.json"):
        try:
            p.unlink()
            removed += 1
        except OSError:
            pass
    return removed


def stats() -> dict[str, int]:
    """Return cache statistics."""
    if not CACHE_DIR.exists():
        return {"entries": 0, "size_bytes": 0}
    files = list(CACHE_DIR.glob("*.json"))
    total_size = sum(f.stat().st_size for f in files)
    return {"entries": len(files), "size_bytes": total_size}

def get_with_fallback(key: str, fetch_fn, ttl: int = DEFAULT_TTL_SECONDS):
    """Try cache first; if miss, call fetch_fn and cache result."""
    cached = get(key, ttl=ttl)
    if cached is not None:
        return cached
    data = fetch_fn()
    if data is not None:
        set(key, data)
    return data


def prefetch(keys, fetch_fn, ttl: int = DEFAULT_TTL_SECONDS) -> int:
    """Batch fetch missing keys and store them. Returns count fetched."""
    fetched = 0
    for key in keys:
        if get(key, ttl=ttl) is None:
            data = fetch_fn(key)
            if data is not None:
                set(key, data)
                fetched += 1
    return fetched


def enforce_size_limit(max_bytes: int = 100 * 1024 * 1024) -> int:
    """LRU eviction: remove oldest files until total size <= max_bytes."""
    if not CACHE_DIR.exists():
        return 0
    files = [(f, f.stat().st_mtime, f.stat().st_size) for f in CACHE_DIR.glob("*.json")]
    files.sort(key=lambda x: x[1])  # oldest first
    total = sum(sz for _, _, sz in files)
    removed = 0
    while total > max_bytes and files:
        f, _, sz = files.pop(0)
        try:
            f.unlink()
            total -= sz
            removed += 1
        except OSError:
            pass
    return removed


def get_offline(key: str) -> Any | None:
    """Read cached data without expiry check (offline mode)."""
    path = _cache_path(key)
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            entry = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None
    print(f"[CACHE] Offline hit: {key[:80]}...", file=sys.stderr)
    return entry.get("data")


def get_offline(key: str) -> Any | None:
    """Read cached data without expiry check (offline mode)."""
    path = _cache_path(key)
    if not path.exists():
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            entry = json.load(f)
    except (json.JSONDecodeError, OSError):
        return None
    print(f"[CACHE] Offline hit: {key[:80]}...", file=sys.stderr)
    return entry.get("data")


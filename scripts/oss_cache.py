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

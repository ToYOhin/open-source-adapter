#!/usr/bin/env python3
"""oss_platform.py: 平台抽象层，统一 GitHub 与 GitLab API 调用。支持 github.com、gitlab.com 及自建 GitLab 实例。"""

import base64
import os
import json
import re
import socket
import sys
import urllib.error
import urllib.request
import urllib.parse
from typing import Any
from pathlib import Path

from oss_cache import get as cache_get, get_offline as cache_get_offline, set as cache_set

API_STATS = {"requests": 0, "cache_hits": 0, "errors": 0}


def parse_repo_url(url: str) -> tuple[str, str, str, str]:
    """解析仓库 URL。Returns: (platform, host, owner, repo)"""
    m = re.match(r"https?://github\.com/([^/]+)/([^/]+)/?.*", url)
    if m:
        return "github", "github.com", m.group(1), m.group(2)
    m = re.match(r"https?://gitlab\.com/([^/]+)/([^/]+)/?.*", url)
    if m:
        return "gitlab", "gitlab.com", m.group(1), m.group(2)
    m = re.match(r"https?://([^/]+)/([^/]+)/([^/]+)/?.*", url)
    if m:
        return "gitlab", m.group(1), m.group(2), m.group(3)
    raise ValueError(f"Invalid repository URL: {url}")


def resolve_token(platform: str = "github", cli_token: str | None = None) -> str | None:
    """Resolve API token from CLI arg, env var, or config file.
    Priority: cli_token > GITHUB_TOKEN / GITLAB_TOKEN > ~/.oss-adapter/config.json
    """
    if cli_token:
        return cli_token
    env_key = "GITHUB_TOKEN" if platform == "github" else "GITLAB_TOKEN"
    env_token = os.environ.get(env_key)
    if env_token:
        return env_token
    config_path = Path.home() / ".oss-adapter" / "config.json"
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            key = "github_token" if platform == "github" else "gitlab_token"
            return cfg.get(key)
        except (json.JSONDecodeError, OSError):
            pass
    return None


def reset_api_stats() -> None:
    API_STATS.update({"requests": 0, "cache_hits": 0, "errors": 0})


def print_api_stats() -> None:
    print(
        f"[STATS] API requests={API_STATS['requests']}, cache_hits={API_STATS['cache_hits']}, errors={API_STATS['errors']}",
        file=sys.stderr,
    )


def create_adapter(url: str, token: str | None = None, gitlab_url: str | None = None, use_cache: bool = True, offline: bool = False):
    """Factory: 根据 URL 创建对应 adapter。"""
    platform, host, owner, repo = parse_repo_url(url)
    if platform == "github":
        adapter = GitHubAdapter(owner, repo, token, use_cache=use_cache, offline=offline)
        adapter.offline = offline
        return adapter
    base = gitlab_url or f"https://{host}"
    adapter = GitLabAdapter(owner, repo, token, base_url=base, use_cache=use_cache, offline=offline)
    adapter.offline = offline
    return adapter


class PlatformAdapter:
    """平台适配器基类。"""

    def __init__(self, owner: str, repo: str, token: str | None = None, use_cache: bool = True, offline: bool = False):
        self.owner = owner
        self.repo = repo
        self.token = token
        self.use_cache = use_cache
        self.offline = offline

    def fetch_repo_info(self) -> dict | None:
        raise NotImplementedError

    def fetch_commits(self, per_page: int = 1) -> list | None:
        raise NotImplementedError

    def fetch_releases(self, per_page: int = 30) -> list | None:
        raise NotImplementedError

    def fetch_file(self, path: str, ref: str | None = None) -> dict | None:
        """返回 GitHub-style contents 响应（含 base64 content），文件不存在返回 None。"""
        raise NotImplementedError

    def fetch_directory(self, path: str, ref: str | None = None) -> list | None:
        raise NotImplementedError

    def fetch_branch_protection(self, branch: str) -> dict | None:
        raise NotImplementedError

    def fetch_contributors(self, per_page: int = 100) -> list | None:
        raise NotImplementedError

    def fetch_workflows(self) -> list | None:
        raise NotImplementedError

    def fetch_readme(self) -> str:
        raise NotImplementedError

    def fetch_changelog(self) -> str:
        raise NotImplementedError

    def has_security_advisories(self) -> bool:
        return True

    def get_platform_name(self) -> str:
        raise NotImplementedError


class GitHubAdapter(PlatformAdapter):
    def __init__(self, owner: str, repo: str, token: str | None = None, use_cache: bool = True, offline: bool = False):
        super().__init__(owner, repo, token, use_cache, offline)

    def _api_get(self, path: str, timeout: int = 15) -> Any | None:
        headers = {"Accept": "application/vnd.github.v3+json", "User-Agent": "oss-eval/2.0"}
        if self.token:
            headers["Authorization"] = f"token {self.token}"
        if self.use_cache:
            cached = cache_get_offline(path) if self.offline else cache_get(path)
            if cached is not None:
                API_STATS["cache_hits"] += 1
                return cached
        if self.offline:
            API_STATS["errors"] += 1
            print(f"[OFFLINE] Cache miss for {path[:80]}", file=sys.stderr)
            return None
        API_STATS["requests"] += 1
        req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.load(resp)
                if self.use_cache:
                    cache_set(path, data)
                return data
        except (socket.timeout, TimeoutError):
            print(f"[WARN] Timeout fetching {path}", file=sys.stderr)
            return None
        except urllib.error.HTTPError as e:
            if e.code in (404, 401):
                return None
            if e.code in (403, 429):
                print(f"[WARN] GitHub API rate limited ({e.code}). Use --token for higher limits.", file=sys.stderr)
                return None
            raise

    def fetch_repo_info(self) -> dict | None:
        return self._api_get(f"/repos/{self.owner}/{self.repo}")

    def fetch_commits(self, per_page: int = 1) -> list | None:
        return self._api_get(f"/repos/{self.owner}/{self.repo}/commits?per_page={per_page}")

    def fetch_releases(self, per_page: int = 30) -> list | None:
        return self._api_get(f"/repos/{self.owner}/{self.repo}/releases?per_page={per_page}")

    def fetch_file(self, path: str, ref: str | None = None) -> dict | None:
        query = "?" + urllib.parse.urlencode({"ref": ref}) if ref is not None else ""
        return self._api_get(f"/repos/{self.owner}/{self.repo}/contents/{urllib.parse.quote(path, safe='/')}{query}")

    def fetch_directory(self, path: str, ref: str | None = None) -> list | None:
        query = "?" + urllib.parse.urlencode({"ref": ref}) if ref is not None else ""
        return self._api_get(f"/repos/{self.owner}/{self.repo}/contents/{urllib.parse.quote(path, safe='/')}{query}")

    def fetch_branch_protection(self, branch: str) -> dict | None:
        return self._api_get(f"/repos/{self.owner}/{self.repo}/branches/{urllib.parse.quote(branch, safe='')}/protection")

    def fetch_contributors(self, per_page: int = 100) -> list | None:
        return self._api_get(f"/repos/{self.owner}/{self.repo}/contributors?per_page={per_page}")

    def fetch_workflows(self) -> list | None:
        return self._api_get(f"/repos/{self.owner}/{self.repo}/contents/.github/workflows")

    def fetch_readme(self) -> str:
        readme_meta = self._api_get(f"/repos/{self.owner}/{self.repo}/readme")
        if readme_meta and isinstance(readme_meta, dict) and "content" in readme_meta:
            try:
                return base64.b64decode(readme_meta["content"]).decode("utf-8")
            except (ValueError, UnicodeDecodeError):
                pass
        for name in ("README.md", "README.rst", "README", "readme.md"):
            item = self._api_get(f"/repos/{self.owner}/{self.repo}/contents/{name}")
            if item and isinstance(item, dict) and "content" in item:
                try:
                    return base64.b64decode(item["content"]).decode("utf-8")
                except (ValueError, UnicodeDecodeError):
                    pass
        return ""

    def fetch_changelog(self) -> str:
        candidates = (
            "CHANGELOG.md", "CHANGES.md", "HISTORY.md", "NEWS.md",
            "CHANGELOG.rst", "CHANGES.rst", "HISTORY.rst", "NEWS.rst",
            "CHANGELOG", "CHANGES", "HISTORY", "NEWS",
        )
        for name in candidates:
            item = self._api_get(f"/repos/{self.owner}/{self.repo}/contents/{name}")
            if item and isinstance(item, dict) and "content" in item:
                try:
                    return base64.b64decode(item["content"]).decode("utf-8")
                except (ValueError, UnicodeDecodeError):
                    pass
        return ""

    def has_security_advisories(self) -> bool:
        return True

    def get_platform_name(self) -> str:
        return "github"


class GitLabAdapter(PlatformAdapter):
    def __init__(self, owner: str, repo: str, token: str | None = None, base_url: str = "https://gitlab.com", use_cache: bool = True, offline: bool = False):
        super().__init__(owner, repo, token, use_cache, offline)
        self.base_url = base_url.rstrip("/")
        self.project_id = urllib.parse.quote(f"{owner}/{repo}", safe="")

    def _cache_key(self, path: str) -> str:
        return f"gitlab:{self.base_url}:{self.project_id}:{path}"

    def _api_get(self, path: str, timeout: int = 15) -> Any | None:
        headers = {"User-Agent": "oss-eval/2.0"}
        if self.token:
            headers["PRIVATE-TOKEN"] = self.token
        url = f"{self.base_url}/api/v4{path}"
        cache_key = self._cache_key(path)
        if self.use_cache:
            cached = cache_get_offline(cache_key) if self.offline else cache_get(cache_key)
            if cached is not None:
                API_STATS["cache_hits"] += 1
                return cached
        if self.offline:
            API_STATS["errors"] += 1
            print(f"[OFFLINE] Cache miss for {cache_key[:80]}", file=sys.stderr)
            return None
        API_STATS["requests"] += 1
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.load(resp)
                if self.use_cache:
                    cache_set(cache_key, data)
                return data
        except (socket.timeout, TimeoutError):
            print(f"[WARN] Timeout fetching {url}", file=sys.stderr)
            return None
        except urllib.error.HTTPError as e:
            if e.code in (404, 401):
                return None
            print(f"[WARN] GitLab API error ({e.code}): {url}", file=sys.stderr)
            return None
        except urllib.error.URLError:
            return None

    def _fetch_raw(self, path: str, timeout: int = 15) -> str | None:
        headers = {"User-Agent": "oss-eval/2.0"}
        if self.token:
            headers["PRIVATE-TOKEN"] = self.token
        url = f"{self.base_url}/api/v4{path}"
        cache_key = self._cache_key(path)
        if self.use_cache:
            cached = cache_get_offline(cache_key) if self.offline else cache_get(cache_key)
            if cached is not None:
                API_STATS["cache_hits"] += 1
                return cached
        if self.offline:
            API_STATS["errors"] += 1
            print(f"[OFFLINE] Cache miss for {cache_key[:80]}", file=sys.stderr)
            return None
        API_STATS["requests"] += 1
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read().decode("utf-8")
                if self.use_cache:
                    cache_set(cache_key, data)
                return data
        except urllib.error.HTTPError as e:
            API_STATS["errors"] += 1
            if e.code in (404, 401):
                return None
            return None
        except (socket.timeout, TimeoutError, urllib.error.URLError):
            API_STATS["errors"] += 1
            return None

    def fetch_repo_info(self) -> dict | None:
        info = self._api_get(f"/projects/{self.project_id}")
        if info is None:
            return None
        license_info = info.get("license", {}) or {}
        if isinstance(license_info, str):
            license_info = {"key": license_info, "name": license_info, "spdx_id": license_info}
        elif isinstance(license_info, dict):
            if "spdx_id" not in license_info and "key" in license_info:
                license_info = dict(license_info)
                license_info["spdx_id"] = license_info["key"]
        return {
            "license": license_info,
            "stargazers_count": info.get("star_count", 0),
            "forks_count": info.get("forks_count", 0),
            "open_issues_count": info.get("open_issues_count", 0),
            "archived": info.get("archived", False),
            "default_branch": info.get("default_branch", "main"),
            "topics": info.get("topics", []),
            "language": info.get("language", "Unknown"),
            "created_at": info.get("created_at", "N/A"),
            "pushed_at": info.get("last_activity_at") or info.get("last_repository_updated_at") or info.get("updated_at", "N/A"),
            "size": info.get("statistics", {}).get("repository_size", 0) // 1024,
        }

    def fetch_commits(self, per_page: int = 1) -> list | None:
        commits = self._api_get(f"/projects/{self.project_id}/repository/commits?per_page={per_page}")
        if not commits:
            return None
        result = []
        for c in commits:
            result.append({
                "commit": {
                    "committer": {"date": c.get("committed_date") or c.get("created_at")},
                    "verification": {"verified": False},
                }
            })
        return result

    def fetch_releases(self, per_page: int = 30) -> list | None:
        releases = self._api_get(f"/projects/{self.project_id}/releases?per_page={per_page}")
        if not releases:
            return None
        result = []
        for r in releases:
            assets = []
            for src in r.get("assets", {}).get("links", []):
                assets.append({"name": src.get("name", ""), "url": src.get("url", "")})
            result.append({
                "tag_name": r.get("tag_name", ""),
                "published_at": r.get("released_at") or r.get("created_at"),
                "assets": assets,
            })
        return result

    def fetch_file(self, path: str, ref: str | None = None) -> dict | None:
        query = urllib.parse.urlencode({"ref": ref if ref is not None else "HEAD"})
        raw = self._fetch_raw(
            f"/projects/{self.project_id}/repository/files/{urllib.parse.quote(path, safe='')}/raw?{query}"
        )
        if raw is None:
            return None
        return {"content": base64.b64encode(raw.encode("utf-8")).decode("utf-8")}

    def fetch_directory(self, path: str, ref: str | None = None) -> list | None:
        query = urllib.parse.urlencode({"path": path, "ref": ref if ref is not None else "HEAD"})
        items = self._api_get(
            f"/projects/{self.project_id}/repository/tree?{query}"
        )
        if not items:
            return None
        return [{"name": i.get("name", ""), "path": i.get("path", ""), "type": "file" if i.get("type") == "blob" else "dir"}
                for i in items]

    def fetch_branch_protection(self, branch: str) -> dict | None:
        return None

    def fetch_contributors(self, per_page: int = 100) -> list | None:
        return self._api_get(f"/projects/{self.project_id}/repository/contributors?per_page={per_page}")

    def fetch_workflows(self) -> list | None:
        ci_config = self.fetch_file(".gitlab-ci.yml")
        if ci_config is not None:
            return [{"name": "GitLab CI", "path": ".gitlab-ci.yml"}]
        return None

    def fetch_readme(self) -> str:
        for name in ("README.md", "README.rst", "README", "readme.md"):
            raw = self._fetch_raw(
                f"/projects/{self.project_id}/repository/files/{urllib.parse.quote(name, safe='')}/raw?ref=HEAD"
            )
            if raw is not None:
                return raw
        return ""

    def fetch_changelog(self) -> str:
        candidates = (
            "CHANGELOG.md", "CHANGES.md", "HISTORY.md", "NEWS.md",
            "CHANGELOG.rst", "CHANGES.rst", "HISTORY.rst", "NEWS.rst",
            "CHANGELOG", "CHANGES", "HISTORY", "NEWS",
        )
        for name in candidates:
            raw = self._fetch_raw(
                f"/projects/{self.project_id}/repository/files/{urllib.parse.quote(name, safe='')}/raw?ref=HEAD"
            )
            if raw is not None:
                return raw
        return ""

    def has_security_advisories(self) -> bool:
        return False

    def get_platform_name(self) -> str:
        return "gitlab"

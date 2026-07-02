#!/usr/bin/env python3
"""
oss_analyze.py: 自动读取 GitHub 项目 README/CHANGELOG 并提取关键信息。

功能:
    - 获取 README（支持 .md/.rst/无后缀）并提取项目描述、安装方式、使用示例
    - 获取 CHANGELOG（支持 CHANGELOG.md / CHANGES.md / HISTORY.md / NEWS.md）
    - 提取最新版本变更、Breaking Changes、弃用信息
    - 评估维护状态（最新更新日期、版本发布频率）

用法:
    python oss_analyze.py <github-url> [--json] [--token <gh-token>]

示例:
    python oss_analyze.py https://github.com/axios/axios
    python oss_analyze.py https://github.com/axios/axios --json
"""

import argparse
import base64
import json
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from oss_eval import github_api
from oss_platform import parse_repo_url, create_adapter, resolve_token, reset_api_stats, print_api_stats


@dataclass
class ReadmeInfo:
    description: str = ""
    install_cmd: str = ""
    usage_example: str = ""
    badges: list[str] = field(default_factory=list)
    has_contributing_guide: bool = False
    has_code_of_conduct: bool = False


@dataclass
class ChangelogEntry:
    version: str = ""
    date: str = ""
    summary: str = ""
    breaking_changes: list[str] = field(default_factory=list)
    deprecations: list[str] = field(default_factory=list)
    security_fixes: list[str] = field(default_factory=list)


@dataclass
class AnalysisResult:
    owner: str = ""
    repo: str = ""
    url: str = ""
    readme: ReadmeInfo = field(default_factory=ReadmeInfo)
    changelog: list[ChangelogEntry] = field(default_factory=list)
    latest_version: str = ""
    latest_version_date: str = ""
    maintenance_status: str = ""  # "active", "stale", "archived", "unknown"
    recommended_action: str = ""


def decode_github_content(content_item: dict | None) -> str:
    """Decode base64 content from GitHub API contents response."""
    if content_item is None:
        return ""
    if isinstance(content_item, dict) and "content" in content_item:
        try:
            return base64.b64decode(content_item["content"]).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            return ""
    return ""


def fetch_readme(owner: str, repo: str, token: str | None = None, use_cache: bool = True) -> str:
    """Fetch README content via GitHub API."""
    # Try the dedicated /readme endpoint first
    readme_meta = github_api(f"/repos/{owner}/{repo}/readme", token, use_cache=use_cache)
    if readme_meta and isinstance(readme_meta, dict):
        content = decode_github_content(readme_meta)
        if content:
            return content
    # Fallback: try common filenames
    for name in ("README.md", "README.rst", "README", "readme.md"):
        item = github_api(f"/repos/{owner}/{repo}/contents/{name}", token, use_cache=use_cache)
        content = decode_github_content(item)
        if content:
            return content
    return ""


def fetch_changelog(owner: str, repo: str, token: str | None = None, use_cache: bool = True) -> str:
    """Fetch CHANGELOG content via GitHub API."""
    candidates = (
        "CHANGELOG.md", "CHANGES.md", "HISTORY.md", "NEWS.md",
        "CHANGELOG.rst", "CHANGES.rst", "HISTORY.rst", "NEWS.rst",
        "CHANGELOG", "CHANGES", "HISTORY", "NEWS",
    )
    for name in candidates:
        item = github_api(f"/repos/{owner}/{repo}/contents/{name}", token, use_cache=use_cache)
        content = decode_github_content(item)
        if content:
            return content
    return ""


def extract_readme_info(text: str) -> ReadmeInfo:
    """Parse README text and extract structured info."""
    info = ReadmeInfo()
    lines = text.splitlines()

    # Description: first non-empty paragraph after the H1
    desc_lines = []
    in_desc = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# ") and not in_desc:
            in_desc = True
            continue
        if in_desc:
            if stripped == "":
                if desc_lines:
                    break
                continue
            if stripped.startswith("##") or stripped.startswith("-") or stripped.startswith("*"):
                break
            desc_lines.append(stripped)
    info.description = " ".join(desc_lines)[:500]

    # Installation command: look for code block after "Install" or "Getting Started"
    install_pattern = re.compile(
        r"(?i)^#{1,3}\s*(?:install|installation|getting started|quick start)",
        re.MULTILINE,
    )
    m = install_pattern.search(text)
    if m:
        block_start = text.find("```", m.end())
        if block_start != -1:
            block_end = text.find("```", block_start + 3)
            if block_end != -1:
                info.install_cmd = text[block_start + 3:block_end].strip()

    # Usage example: first code block after "Usage" or "Example"
    usage_pattern = re.compile(
        r"(?i)^#{1,3}\s*(?:usage|example|quickstart|getting started)",
        re.MULTILINE,
    )
    m = usage_pattern.search(text)
    if m:
        block_start = text.find("```", m.end())
        if block_start != -1:
            block_end = text.find("```", block_start + 3)
            if block_end != -1:
                info.usage_example = text[block_start + 3:block_end].strip()

    # Badges (Markdown image links on first 20 lines)
    for line in lines[:20]:
        if "![" in line and "](" in line:
            info.badges.append(line.strip())

    # Contributing guide
    info.has_contributing_guide = bool(re.search(r"(?i)contributing", text))
    info.has_code_of_conduct = bool(re.search(r"(?i)code of conduct", text))

    return info


def extract_changelog_entries(text: str, max_entries: int = 5) -> list[ChangelogEntry]:
    """Parse CHANGELOG text and extract version entries."""
    entries: list[ChangelogEntry] = []

    # Common version header patterns
    # ## [1.2.3] - 2024-01-01
    # ## 1.2.3 (2024-01-01)
    # ### 1.2.3
    # # v1.2.3
    version_patterns = [
        re.compile(r"^#{1,3}\s*\[?v?([\d\w\.\-+]+)\]?\s*[-–—]?\s*\(?([\d\-]{4,10})\)?", re.MULTILINE),
        re.compile(r"^#{1,3}\s*\[?v?([\d\w\.\-+]+)\]?", re.MULTILINE),
    ]

    # Find all version headers
    matches = []
    for pat in version_patterns:
        for m in pat.finditer(text):
            matches.append((m.start(), m.group(1), m.group(2) if len(m.groups()) > 1 else ""))
        if matches:
            break

    if not matches:
        return entries

    # Sort by position
    matches.sort(key=lambda x: x[0])

    for i, (pos, version, date_str) in enumerate(matches[:max_entries]):
        end_pos = matches[i + 1][0] if i + 1 < len(matches) else len(text)
        section = text[pos:end_pos]

        entry = ChangelogEntry(version=version, date=date_str)

        # Extract bullet points
        bullets = re.findall(r"^[-*]\s+(.+)$", section, re.MULTILINE)

        for bullet in bullets:
            low = bullet.lower()
            if "breaking" in low or "incompatible" in low or "removed" in low:
                entry.breaking_changes.append(bullet)
            elif "deprecat" in low:
                entry.deprecations.append(bullet)
            elif "security" in low or "cve" in low or "vulnerab" in low:
                entry.security_fixes.append(bullet)
            else:
                entry.summary = entry.summary or bullet

        entries.append(entry)

    return entries


def determine_maintenance_status(
    latest_commit_days: int | None,
    latest_release_date: str | None,
    archived: bool,
) -> tuple[str, str]:
    """Return (status, recommendation) based on recency signals."""
    if archived:
        return "archived", "Repository is archived. Evaluate alternatives immediately."

    if latest_commit_days is None:
        return "unknown", "Unable to determine maintenance status from available data."

    if latest_commit_days <= 30:
        return "active", "Project is actively maintained. Safe to adopt."
    elif latest_commit_days <= 90:
        return "slowing", "Recent activity within 3 months. Monitor for continued maintenance."
    elif latest_commit_days <= 365:
        return "stale", "Low activity in past year. Consider community forks or alternatives."
    else:
        return "unmaintained", "Project appears unmaintained. Avoid for new projects."


def analyze(
    owner: str,
    repo: str,
    url: str,
    token: str | None = None,
    use_cache: bool = True,
    offline: bool = False,
    adapter=None,
) -> AnalysisResult:
    """Main analysis entrypoint."""
    result = AnalysisResult(owner=owner, repo=repo, url=url)
    if adapter is None:
        adapter = create_adapter(url, token, use_cache=use_cache, offline=offline)

    info = adapter.fetch_repo_info()
    if info is None:
        raise RuntimeError(f"Could not fetch repo info for {owner}/{repo}")

    archived = info.get("archived", False)
    pushed_at = info.get("pushed_at")
    latest_commit_days = None
    if pushed_at:
        dt = datetime.fromisoformat(pushed_at.replace("Z", "+00:00"))
        latest_commit_days = (datetime.now(timezone.utc) - dt).days

    # Releases
    releases = adapter.fetch_releases(per_page=1)
    latest_release_date = None
    if releases and isinstance(releases, list) and len(releases) > 0:
        published = releases[0].get("published_at")
        if published:
            latest_release_date = published[:10]
        result.latest_version = releases[0].get("tag_name", "")
        result.latest_version_date = latest_release_date or ""

    # README
    readme_text = adapter.fetch_readme()
    if readme_text:
        result.readme = extract_readme_info(readme_text)

    # CHANGELOG
    changelog_text = adapter.fetch_changelog()
    if changelog_text:
        result.changelog = extract_changelog_entries(changelog_text)

    # Maintenance status
    status, action = determine_maintenance_status(latest_commit_days, latest_release_date, archived)
    result.maintenance_status = status
    result.recommended_action = action

    return result


def render_markdown(result: AnalysisResult) -> str:
    lines = [
        f"# OSS Analysis: {result.owner}/{result.repo}",
        "",
        f"- **URL**: {result.url}",
        f"- **Maintenance Status**: {result.maintenance_status}",
        f"- **Latest Version**: {result.latest_version or 'N/A'} ({result.latest_version_date or 'N/A'})",
        "",
    ]

    if result.readme.description:
        lines.extend(["## Description", "", result.readme.description, ""])

    if result.readme.install_cmd:
        lines.extend(["## Installation", "", f"```bash\n{result.readme.install_cmd}\n```", ""])

    if result.readme.usage_example:
        lines.extend(["## Usage Example", "", f"```\n{result.readme.usage_example}\n```", ""])

    lines.extend(["## Repository Health", ""])
    lines.append(f"- **CONTRIBUTING.md**: {'Yes' if result.readme.has_contributing_guide else 'No'}")
    lines.append(f"- **Code of Conduct**: {'Yes' if result.readme.has_code_of_conduct else 'No'}")
    lines.append("")

    if result.changelog:
        lines.extend(["## Recent Changelog", ""])
        for entry in result.changelog:
            lines.append(f"### {entry.version}" + (f" ({entry.date})" if entry.date else ""))
            if entry.breaking_changes:
                lines.append("**Breaking Changes:**")
                for bc in entry.breaking_changes:
                    lines.append(f"- {bc}")
            if entry.deprecations:
                lines.append("**Deprecations:**")
                for dep in entry.deprecations:
                    lines.append(f"- {dep}")
            if entry.security_fixes:
                lines.append("**Security Fixes:**")
                for sf in entry.security_fixes:
                    lines.append(f"- {sf}")
            if entry.summary:
                lines.append(f"- {entry.summary}")
            lines.append("")
    else:
        lines.extend(["## Recent Changelog", "", "No CHANGELOG file found.", ""])

    lines.extend(["## Recommendation", "", result.recommended_action, ""])

    return "\n".join(lines)


def render_json(result: AnalysisResult) -> str:
    payload = {
        "owner": result.owner,
        "repo": result.repo,
        "url": result.url,
        "maintenance_status": result.maintenance_status,
        "latest_version": result.latest_version,
        "latest_version_date": result.latest_version_date,
        "readme": {
            "description": result.readme.description,
            "install_cmd": result.readme.install_cmd,
            "usage_example": result.readme.usage_example,
            "badges": result.readme.badges,
            "has_contributing_guide": result.readme.has_contributing_guide,
            "has_code_of_conduct": result.readme.has_code_of_conduct,
        },
        "changelog": [
            {
                "version": e.version,
                "date": e.date,
                "summary": e.summary,
                "breaking_changes": e.breaking_changes,
                "deprecations": e.deprecations,
                "security_fixes": e.security_fixes,
            }
            for e in result.changelog
        ],
        "recommended_action": result.recommended_action,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description="Analyze a project's README and CHANGELOG (GitHub + GitLab)")
    parser.add_argument("url", help="Repository URL (GitHub or GitLab)")
    parser.add_argument("--token", help="GitHub personal access token")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    parser.add_argument("--no-cache", action="store_true", help="Skip local cache")
    parser.add_argument("--offline", action="store_true", help="Offline mode: use cache only")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print detailed progress")
    parser.add_argument("--gitlab-url", help="Base URL for self-hosted GitLab instance")
    args = parser.parse_args()

    try:
        platform, host, owner, repo = parse_repo_url(args.url)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    token = resolve_token(platform, args.token)
    adapter = create_adapter(args.url, token, gitlab_url=args.gitlab_url, use_cache=not args.no_cache, offline=args.offline)

    if args.verbose:
        reset_api_stats()

    print(f"Analyzing {owner}/{repo} ...", file=sys.stderr)
    start = time.time()

    try:
        result = analyze(owner, repo, args.url, token, use_cache=not args.no_cache, offline=args.offline, adapter=adapter)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    elapsed = time.time() - start
    print(f"Done in {elapsed:.1f}s", file=sys.stderr)

    if args.verbose:
        print_api_stats()

    output = render_json(result) if args.json else render_markdown(result)
    print(output)


if __name__ == '__main__':
    import oss_cli
    sys.argv.insert(1, 'analyze')
    oss_cli.main()

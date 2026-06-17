#!/usr/bin/env python3
"""
oss_eval.py: 快速评估 GitHub 开源项目基础信息与安全健康度。

用法:
    python oss_eval.py <github-url> [--output eval.md] [--token <gh-token>]

示例:
    python oss_eval.py https://github.com/axios/axios
    python oss_eval.py https://github.com/axios/axios --output axios-eval.md --token ghp_xxx
"""

import argparse
import json
import re
import socket
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone


def parse_github_url(url: str) -> tuple[str, str]:
    m = re.match(r"https?://github\.com/([^/]+)/([^/]+)/?.*", url)
    if not m:
        raise ValueError(f"Invalid GitHub URL: {url}")
    return m.group(1), m.group(2)


def github_api(path: str, token: str | None = None) -> dict | None:
    headers = {"Accept": "application/vnd.github.v3+json", "User-Agent": "oss-eval/1.1"}
    if token:
        headers["Authorization"] = f"token {token}"
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.load(resp)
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


def fmt_date(iso: str | None) -> str:
    if not iso:
        return "N/A"
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    days = (datetime.now(timezone.utc) - (dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt)).days
    return f"{iso[:10]} ({days} days ago)"


def main():
    parser = argparse.ArgumentParser(description="Evaluate a GitHub open-source project")
    parser.add_argument("url", help="GitHub repository URL")
    parser.add_argument("--output", "-o", help="Write evaluation to markdown file")
    parser.add_argument("--token", help="GitHub personal access token for higher rate limits")
    args = parser.parse_args()

    try:
        owner, repo = parse_github_url(args.url)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    # Fetch data
    info = github_api(f"/repos/{owner}/{repo}", args.token)
    if info is None:
        print(f"Error: Could not fetch repo info for {owner}/{repo}", file=sys.stderr)
        sys.exit(1)

    commits = github_api(f"/repos/{owner}/{repo}/commits?per_page=1", args.token)
    latest_commit = commits[0]["commit"]["committer"]["date"] if commits else None

    releases = github_api(f"/repos/{owner}/{repo}/releases?per_page=5", args.token)
    latest_release = releases[0] if releases else None

    # Security & governance checks
    security_md = github_api(f"/repos/{owner}/{repo}/contents/SECURITY.md", args.token)
    has_security_policy = security_md is not None

    workflows = github_api(f"/repos/{owner}/{repo}/contents/.github/workflows", args.token)
    has_ci_workflows = workflows is not None and isinstance(workflows, list) and len(workflows) > 0

    # Check for CodeQL / SAST workflows
    has_sast = False
    if workflows and isinstance(workflows, list):
        for wf in workflows:
            name = wf.get("name", "").lower()
            if "codeql" in name or "sast" in name or "security" in name:
                has_sast = True
                break

    # Branch protection (needs push access, may 404 for public repos)
    branch_protection = github_api(f"/repos/{owner}/{repo}/branches/{info.get('default_branch', 'main')}/protection", args.token)
    has_branch_protection = branch_protection is not None

    # PR review requirement (from branch protection if available)
    requires_pr_review = False
    if branch_protection and isinstance(branch_protection, dict):
        reviews = branch_protection.get("required_pull_request_reviews")
        requires_pr_review = reviews is not None

    # Dependabot / Renovate
    dependabot = github_api(f"/repos/{owner}/{repo}/contents/.github/dependabot.yml", args.token)
    renovate = github_api(f"/repos/{owner}/{repo}/contents/renovate.json", args.token)
    has_dep_update_tool = dependabot is not None or renovate is not None

    # Signed commits (last 10)
    recent_commits = github_api(f"/repos/{owner}/{repo}/commits?per_page=10", args.token)
    signed_commits = 0
    if recent_commits and isinstance(recent_commits, list):
        signed_commits = sum(1 for c in recent_commits if c.get("commit", {}).get("verification", {}).get("verified", False))

    # Contributors
    contributors = github_api(f"/repos/{owner}/{repo}/contributors?per_page=1", args.token)
    # GitHub doesn't return total count in list, use header if available
    contributor_count = len(contributors) if contributors else 0

    # Dependency files
    dep_files = ["package.json", "requirements.txt", "setup.py", "pyproject.toml",
                 "Cargo.toml", "go.mod", "pom.xml", "build.gradle", "composer.json",
                 "Gemfile", "Podfile", "Package.swift"]
    detected_deps = []
    for dep_file in dep_files:
        content = github_api(f"/repos/{owner}/{repo}/contents/{dep_file}", args.token)
        if content is not None:
            detected_deps.append(dep_file)

    # Binary artifacts in latest release
    binary_assets = []
    if latest_release:
        assets = latest_release.get("assets", [])
        binary_exts = (".exe", ".dll", ".so", ".dylib", ".wasm", ".bin")
        binary_assets = [a["name"] for a in assets if a["name"].lower().endswith(binary_exts)]

    # Release frequency (past 12 months)
    release_count_12m = 0
    if releases:
        now = datetime.now(timezone.utc)
        for rel in releases:
            published = rel.get("published_at")
            if published:
                dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
                if (now - dt).days <= 365:
                    release_count_12m += 1

    # Extract basic info
    license_name = info.get("license", {}).get("name", "Unknown")
    license_spdx = info.get("license", {}).get("spdx_id", "Unknown")
    stars = info.get("stargazers_count", 0)
    forks = info.get("forks_count", 0)
    open_issues = info.get("open_issues_count", 0)
    created = info.get("created_at", "N/A")[:10]
    pushed = info.get("pushed_at", "N/A")[:10]
    size_kb = info.get("size", 0)
    archived = info.get("archived", False)
    topics = info.get("topics", [])
    language = info.get("language", "Unknown")
    watchers = info.get("watchers_count", 0)
    default_branch = info.get("default_branch", "main")

    lines = [
        f"# OSS Evaluation: {owner}/{repo}",
        "",
        f"- **URL**: {args.url}",
        f"- **License**: {license_name} ({license_spdx})",
        f"- **Language**: {language}",
        f"- **Stars**: {stars:,}  |  **Forks**: {forks:,}  |  **Watchers**: {watchers:,}",
        f"- **Open Issues**: {open_issues:,}",
        f"- **Size**: {size_kb:,} KB",
        f"- **Archived**: {'Yes' if archived else 'No'}",
        f"- **Created**: {created}",
        f"- **Last Pushed**: {fmt_date(pushed)}",
        f"- **Last Commit**: {fmt_date(latest_commit)}",
        "",
    ]

    if latest_release:
        rel_name = latest_release.get("name", latest_release.get("tag_name", "N/A"))
        rel_date = latest_release.get("published_at")
        lines.append(f"- **Latest Release**: {rel_name} ({fmt_date(rel_date)})")
    else:
        lines.append("- **Latest Release**: No releases found")

    lines.append(f"- **Releases (12 months)**: {release_count_12m}")

    if topics:
        lines.append(f"- **Topics**: {', '.join(topics[:8])}")

    if detected_deps:
        lines.append(f"- **Dependency Files**: {', '.join(detected_deps)}")

    # Security & Governance Section
    lines.extend(["", "## Security & Governance", ""])
    lines.append(f"| Check | Status |")
    lines.append(f"|-------|--------|")
    lines.append(f"| Security Policy (SECURITY.md) | {'Yes' if has_security_policy else 'No'} |")
    lines.append(f"| CI Workflows | {'Yes' if has_ci_workflows else 'No'} |")
    lines.append(f"| SAST (CodeQL/Security scans) | {'Yes' if has_sast else 'No'} |")
    lines.append(f"| Branch Protection | {'Yes' if has_branch_protection else 'No (or not visible)'} |")
    lines.append(f"| PR Review Required | {'Yes' if requires_pr_review else 'No (or not visible)'} |")
    lines.append(f"| Dependency Update Tool | {'Yes (' + ('Dependabot' if dependabot else 'Renovate') + ')' if has_dep_update_tool else 'No'} |")
    lines.append(f"| Signed Commits (last 10) | {signed_commits}/10 |")
    lines.append(f"| Binary Assets in Latest Release | {'Yes (' + ', '.join(binary_assets) + ')' if binary_assets else 'No'} |")

    lines.extend(["", "## Quick Assessment", ""])

    # Heuristic assessment
    concerns = []
    if archived:
        concerns.append("- Repository is archived. Consider alternatives.")
    if license_spdx in ("GPL-2.0", "GPL-3.0", "AGPL-3.0"):
        concerns.append(f"- License is {license_spdx}. Check compatibility with your project.")
    if license_spdx == "NOASSERTION":
        concerns.append("- License could not be detected by GitHub. Review the LICENSE file manually.")
    if open_issues > 500 and stars > 0 and open_issues / stars > 0.3:
        concerns.append("- High open-issues-to-stars ratio. May indicate maintenance issues.")
    if latest_commit:
        days = (datetime.now(timezone.utc) - datetime.fromisoformat(latest_commit.replace("Z", "+00:00"))).days
        if days > 730:
            concerns.append(f"- Last commit was {days} days ago. Project appears unmaintained.")
        elif days > 365:
            concerns.append(f"- Last commit was {days} days ago. Project may be unmaintained.")
    if stars < 50 and not archived:
        concerns.append("- Low star count. Review code quality carefully before adoption.")
    if contributor_count <= 1 and stars < 500:
        concerns.append("- Single contributor. Bus factor risk: if maintainer stops, project may stall.")
    if not has_security_policy:
        concerns.append("- No SECURITY.md. If you find a vulnerability, there is no documented disclosure process.")
    if binary_assets:
        concerns.append(f"- Release contains binary artifacts: {', '.join(binary_assets)}. Verify provenance if used in production.")
    if not has_dep_update_tool:
        concerns.append("- No automated dependency update tool detected. Transitive vulnerabilities may go unnoticed.")
    if not detected_deps and language in ("JavaScript", "TypeScript", "Python", "Rust", "Go"):
        concerns.append("- No standard dependency manifest detected. Unusual for this language.")

    if concerns:
        lines.append("**Concerns:**")
        lines.extend(concerns)
    else:
        lines.append("No major concerns from basic heuristics.")

    lines.extend([
        "",
        "## Recommendation",
        "",
        "- [ ] Review license compatibility with your project",
        "- [ ] Run `oss_security.py` for CVE and SBOM analysis",
        "- [ ] Run quickstart experiment in a temp directory",
        "- [ ] Check if there is a more actively maintained alternative",
        "- [ ] Review the latest release notes for breaking changes",
        "- [ ] Assess dependency tree depth and transitive dependencies",
        "",
    ])

    output = "\n".join(lines)
    print(output)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"\nSaved to: {args.output}")


if __name__ == "__main__":
    main()



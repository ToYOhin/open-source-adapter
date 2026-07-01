#!/usr/bin/env python3
"""
oss_eval.py v2: 开源项目综合评估工具（五维评分 + A-F 等级）

用法:
    python oss_eval.py <github-url> [--output eval.md] [--token <gh-token>] [--json]
    python oss_eval.py <github-url> --json --output eval.json

示例:
    python oss_eval.py https://github.com/axios/axios
    python oss_eval.py https://github.com/axios/axios --json --token ghp_xxx
"""

import argparse
import json
import math
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from oss_cache import get as cache_get, set as cache_set
from oss_platform import parse_repo_url, create_adapter, resolve_token, reset_api_stats, print_api_stats


def parse_github_url(url: str) -> tuple[str, str]:
    m = re.match(r"https?://github\.com/([^/]+)/([^/]+)/?.*", url)
    if not m:
        raise ValueError(f"Invalid GitHub URL: {url}")
    return m.group(1), m.group(2)


def github_api(path: str, token: str | None = None, timeout: int = 15, use_cache: bool = True) -> dict | list | None:
    headers = {"Accept": "application/vnd.github.v3+json", "User-Agent": "oss-eval/2.0"}
    if token:
        headers["Authorization"] = f"token {token}"
    if use_cache:
        cached = cache_get(path)
        if cached is not None:
            return cached
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
            if use_cache:
                cache_set(path, data)
            return data
    except (socket.timeout, TimeoutError):
        print(f"[WARN] Timeout fetching {path}", file=sys.stderr)
        return None
    except urllib.error.HTTPError as e:
        if e.code in (404, 401):
            return None
        if e.code in (403, 429):
            retry_after = e.headers.get("Retry-After")
            if retry_after:
                print(f"[WARN] Rate limited ({e.code}), retry after {retry_after}s", file=sys.stderr)
            else:
                print(f"[WARN] GitHub API rate limited ({e.code}). Use --token for higher limits.", file=sys.stderr)
            return None
        raise


def fmt_date(iso: str | None) -> str:
    if not iso:
        return "N/A"
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    days = (datetime.now(timezone.utc) - (dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt)).days
    return f"{iso[:10]} ({days} days ago)"


def days_since(iso: str | None) -> int | None:
    if not iso:
        return None
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - (dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt)).days


# ── Scoring dimensions ───────────────────────────────────────────────────────

@dataclass
class ScoreDimension:
    name: str
    weight: int
    score: float = 0.0
    max_score: float = 100.0
    details: list[str] = field(default_factory=list)

    def weighted(self) -> float:
        return (self.score / self.max_score) * self.weight


@dataclass
class EvalResult:
    owner: str
    repo: str
    url: str
    total_score: float = 0.0
    max_total: float = 100.0
    grade: str = "F"
    dimensions: list[ScoreDimension] = field(default_factory=list)
    raw_data: dict[str, Any] = field(default_factory=dict)
    concerns: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


GRADE_THRESHOLDS = [
    (90, "A"), (80, "B"), (70, "C"), (60, "D"), (50, "E"),
]


def calc_grade(score: float) -> str:
    for threshold, grade in GRADE_THRESHOLDS:
        if score >= threshold:
            return grade
    return "F"


def score_license(info: dict) -> ScoreDimension:
    dim = ScoreDimension(name="License", weight=15)
    license_info = info.get("license") or {}
    license_spdx = license_info.get("spdx_id", "NOASSERTION")
    license_name = license_info.get("name", "Unknown")
    dim.details.append(f"Detected: {license_name} ({license_spdx})")

    permissive = {"MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD"}
    weak_copyleft = {"LGPL-2.1", "LGPL-3.0", "MPL-2.0", "EPL-2.0"}
    strong_copyleft = {"GPL-2.0", "GPL-3.0", "AGPL-3.0"}

    if license_spdx in permissive:
        dim.score = 100
        dim.details.append("Permissive license  -  safe for most projects")
    elif license_spdx in weak_copyleft:
        dim.score = 70
        dim.details.append("Weak copyleft  -  review linking/distribution requirements")
    elif license_spdx in strong_copyleft:
        dim.score = 30
        dim.details.append("Strong copyleft  -  significant compatibility constraints")
    elif license_spdx == "NOASSERTION":
        dim.score = 20
        dim.details.append("License not detected by GitHub  -  manual review required")
    else:
        dim.score = 50
        dim.details.append("Uncommon license  -  verify compatibility manually")

    return dim


def score_activity(info: dict, latest_commit_days: int | None, releases_12m: int) -> ScoreDimension:
    dim = ScoreDimension(name="Activity", weight=25)
    stars = info.get("stargazers_count", 0)
    open_issues = info.get("open_issues_count", 0)
    pushed_days = days_since(info.get("pushed_at"))

    # Commit recency (0-40)
    if latest_commit_days is None:
        dim.details.append("Cannot determine last commit date")
        commit_score = 0
    elif latest_commit_days <= 7:
        commit_score = 40
        dim.details.append(f"Last commit {latest_commit_days} days ago  -  very active")
    elif latest_commit_days <= 30:
        commit_score = 35
        dim.details.append(f"Last commit {latest_commit_days} days ago  -  active")
    elif latest_commit_days <= 90:
        commit_score = 25
        dim.details.append(f"Last commit {latest_commit_days} days ago  -  moderately active")
    elif latest_commit_days <= 180:
        commit_score = 15
        dim.details.append(f"Last commit {latest_commit_days} days ago  -  low activity")
    elif latest_commit_days <= 365:
        commit_score = 8
        dim.details.append(f"Last commit {latest_commit_days} days ago  -  stale")
    else:
        commit_score = 0
        dim.details.append(f"Last commit {latest_commit_days} days ago  -  possibly unmaintained")

    # Release frequency (0-30)
    if releases_12m >= 12:
        release_score = 30
        dim.details.append(f"{releases_12m} releases in 12mo  -  excellent cadence")
    elif releases_12m >= 6:
        release_score = 25
        dim.details.append(f"{releases_12m} releases in 12mo  -  good cadence")
    elif releases_12m >= 3:
        release_score = 18
        dim.details.append(f"{releases_12m} releases in 12mo  -  moderate cadence")
    elif releases_12m >= 1:
        release_score = 10
        dim.details.append(f"{releases_12m} release(s) in 12mo  -  sparse")
    else:
        release_score = 0
        dim.details.append("No releases in past 12 months")

    # Issue health (0-20)
    if stars > 0:
        ratio = open_issues / stars
        if ratio < 0.05:
            issue_score = 20
            dim.details.append(f"Issue ratio {ratio:.2%}  -  healthy")
        elif ratio < 0.15:
            issue_score = 15
            dim.details.append(f"Issue ratio {ratio:.2%}  -  acceptable")
        elif ratio < 0.30:
            issue_score = 8
            dim.details.append(f"Issue ratio {ratio:.2%}  -  elevated")
        else:
            issue_score = 3
            dim.details.append(f"Issue ratio {ratio:.2%}  -  concerning")
    else:
        issue_score = 10
        dim.details.append("No stars data for issue ratio")

    # Push recency bonus (0-10)
    if pushed_days is None:
        push_score = 0
    elif pushed_days <= 30:
        push_score = 10
    elif pushed_days <= 90:
        push_score = 7
    elif pushed_days <= 180:
        push_score = 4
    else:
        push_score = 1

    dim.score = min(100, commit_score + release_score + issue_score + push_score)
    return dim


def score_community(info: dict, contributor_count: int | None) -> ScoreDimension:
    dim = ScoreDimension(name="Community", weight=20)
    stars = info.get("stargazers_count", 0)
    forks = info.get("forks_count", 0)

    # Popularity (0-40)
    if stars >= 10000:
        pop_score = 40
        dim.details.append(f"{stars:,} stars  -  widely adopted")
    elif stars >= 1000:
        pop_score = 30
        dim.details.append(f"{stars:,} stars  -  well known")
    elif stars >= 100:
        pop_score = 20
        dim.details.append(f"{stars:,} stars  -  niche but known")
    elif stars >= 10:
        pop_score = 10
        dim.details.append(f"{stars:,} stars  -  early/small")
    else:
        pop_score = 3
        dim.details.append(f"{stars:,} stars  -  very small")

    # Contributor diversity (0-40)
    if contributor_count is None:
        contrib_score = 10
        dim.details.append("Contributor count unknown")
    elif contributor_count >= 50:
        contrib_score = 40
        dim.details.append(f"{contributor_count}+ contributors  -  diverse")
    elif contributor_count >= 10:
        contrib_score = 32
        dim.details.append(f"{contributor_count} contributors  -  healthy")
    elif contributor_count >= 3:
        contrib_score = 22
        dim.details.append(f"{contributor_count} contributors  -  small team")
    elif contributor_count >= 2:
        contrib_score = 12
        dim.details.append(f"{contributor_count} contributors  -  duo risk")
    else:
        contrib_score = 3
        dim.details.append("Single contributor  -  high bus factor risk")

    # Forks signal (0-20)
    if forks >= 1000:
        fork_score = 20
    elif forks >= 100:
        fork_score = 15
    elif forks >= 10:
        fork_score = 10
    else:
        fork_score = 5

    dim.score = min(100, pop_score + contrib_score + fork_score)
    return dim


def score_governance(
    has_security_policy: bool,
    has_ci: bool,
    has_sast: bool,
    has_branch_protection: bool,
    requires_pr_review: bool,
    has_dep_update_tool: bool,
    signed_commits_ratio: float,
    has_renovate: bool,
    has_dependabot: bool,
) -> ScoreDimension:
    dim = ScoreDimension(name="Governance", weight=25)

    checks = [
        (has_security_policy, "Security policy (SECURITY.md)", 15),
        (has_ci, "CI workflows", 10),
        (has_sast, "SAST / CodeQL", 10),
        (has_branch_protection, "Branch protection", 10),
        (requires_pr_review, "Mandatory PR review", 10),
        (has_dep_update_tool, "Dependency update automation", 10),
    ]

    score = 0
    for passed, label, pts in checks:
        if passed:
            score += pts
            dim.details.append(f"{label}: Yes (+{pts})")
        else:
            dim.details.append(f"{label}: No")

    # Signed commits (0-25)
    signed_score = int(signed_commits_ratio * 25)
    score += signed_score
    dim.details.append(f"Signed commits: {signed_commits_ratio:.0%} (+{signed_score})")

    # Dependency tool specificity (0-10 bonus for having both)
    if has_dependabot and has_renovate:
        score += 10
        dim.details.append("Both Dependabot and Renovate configured (+10)")
    elif has_dep_update_tool:
        score += 5
        dim.details.append("One dependency update tool configured (+5)")

    dim.score = min(100, score)
    return dim


def score_risk(
    archived: bool,
    binary_assets: list[str],
    license_spdx: str,
    latest_commit_days: int | None,
    detected_deps: list[str],
    size_kb: int,
) -> ScoreDimension:
    dim = ScoreDimension(name="Risk", weight=15)
    score = 100

    if archived:
        score -= 40
        dim.details.append("Repository archived (-40)")

    if binary_assets:
        score -= 15
        dim.details.append(f"Binary assets in release: {', '.join(binary_assets)} (-15)")

    if license_spdx == "NOASSERTION":
        score -= 15
        dim.details.append("License not detected (-15)")

    if latest_commit_days is not None and latest_commit_days > 730:
        score -= 20
        dim.details.append(f"No commits in {latest_commit_days} days (-20)")
    elif latest_commit_days is not None and latest_commit_days > 365:
        score -= 10
        dim.details.append(f"No commits in {latest_commit_days} days (-10)")

    if not detected_deps and size_kb > 50:
        score -= 10
        dim.details.append("No dependency manifest detected for a non-trivial repo (-10)")

    dim.score = max(0, score)
    return dim


# ── Main evaluation ──────────────────────────────────────────────────────────

def evaluate(owner: str, repo: str, url: str, token: str | None, use_cache: bool = True, offline: bool = False, adapter=None) -> EvalResult:
    result = EvalResult(owner=owner, repo=repo, url=url)
    if adapter is None:
        adapter = create_adapter(url, token, use_cache=use_cache, offline=offline)

    info = adapter.fetch_repo_info()
    if info is None:
        raise RuntimeError(f"Could not fetch repo info for {owner}/{repo}")

    # Basic data
    commits = adapter.fetch_commits(per_page=1)
    latest_commit = commits[0]["commit"]["committer"]["date"] if commits else None
    latest_commit_days = days_since(latest_commit)

    releases = adapter.fetch_releases(per_page=30)
    release_count_12m = 0
    if releases and isinstance(releases, list):
        now = datetime.now(timezone.utc)
        for rel in releases:
            published = rel.get("published_at")
            if published:
                dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
                if (now - dt).days <= 365:
                    release_count_12m += 1

    # Security & governance
    security_md = adapter.fetch_file("SECURITY.md")
    has_security_policy = security_md is not None

    workflows = adapter.fetch_directory(".github/workflows")
    has_ci = workflows is not None and isinstance(workflows, list) and len(workflows) > 0

    has_sast = False
    if workflows and isinstance(workflows, list):
        for wf in workflows:
            name = wf.get("name", "").lower()
            path = wf.get("path", "").lower()
            if any(k in name or k in path for k in ("codeql", "sast", "security", "semgrep", "snyk")):
                has_sast = True
                break

    default_branch = info.get("default_branch", "main")
    branch_protection = adapter.fetch_branch_protection(default_branch)
    has_branch_protection = branch_protection is not None

    requires_pr_review = False
    if branch_protection and isinstance(branch_protection, dict):
        reviews = branch_protection.get("required_pull_request_reviews")
        requires_pr_review = reviews is not None

    dependabot = adapter.fetch_file(".github/dependabot.yml")
    renovate = adapter.fetch_file("renovate.json")
    has_dependabot = dependabot is not None
    has_renovate = renovate is not None
    has_dep_update_tool = has_dependabot or has_renovate

    recent_commits = adapter.fetch_commits(per_page=10)
    signed_count = 0
    if recent_commits and isinstance(recent_commits, list):
        signed_count = sum(
            1 for c in recent_commits
            if c.get("commit", {}).get("verification", {}).get("verified", False)
        )
    signed_ratio = signed_count / 10 if recent_commits and isinstance(recent_commits, list) else 0

    # Contributors
    contributors_page = adapter.fetch_contributors(per_page=100)
    contributor_count = len(contributors_page) if contributors_page and isinstance(contributors_page, list) else None

    # Dependency files
    dep_files = [
        "package.json", "requirements.txt", "setup.py", "pyproject.toml",
        "Cargo.toml", "go.mod", "pom.xml", "build.gradle", "composer.json",
        "Gemfile", "Podfile", "Package.swift", "yarn.lock", "pnpm-lock.yaml",
        "package-lock.json", "uv.lock", "poetry.lock",
    ]
    detected_deps = []
    for dep_file in dep_files:
        content = adapter.fetch_file(dep_file)
        if content is not None:
            detected_deps.append(dep_file)

    # Binary artifacts
    binary_assets = []
    if releases and isinstance(releases, list) and len(releases) > 0:
        assets = releases[0].get("assets", [])
        binary_exts = (".exe", ".dll", ".so", ".dylib", ".wasm", ".bin", ".a", ".lib")
        binary_assets = [a["name"] for a in assets if a["name"].lower().endswith(binary_exts)]

    # Build dimensions
    license_spdx = info.get("license", {}).get("spdx_id", "NOASSERTION")
    archived = info.get("archived", False)
    size_kb = info.get("size", 0)

    dim_license = score_license(info)
    dim_activity = score_activity(info, latest_commit_days, release_count_12m)
    dim_community = score_community(info, contributor_count)
    dim_governance = score_governance(
        has_security_policy, has_ci, has_sast, has_branch_protection,
        requires_pr_review, has_dep_update_tool, signed_ratio,
        has_renovate, has_dependabot,
    )
    dim_risk = score_risk(archived, binary_assets, license_spdx, latest_commit_days, detected_deps, size_kb)

    # GitLab Risk downgrade: platform lacks Security Advisories
    if not adapter.has_security_advisories():
        dim_risk.score = max(0, dim_risk.score - 10)
        dim_risk.details.append("Platform lacks Security Advisories (GitLab) (-10)")

    result.dimensions = [dim_license, dim_activity, dim_community, dim_governance, dim_risk]
    result.total_score = sum(d.weighted() for d in result.dimensions)
    result.grade = calc_grade(result.total_score)

    # Raw data for JSON export
    result.raw_data = {
        "license_spdx": license_spdx,
        "language": info.get("language", "Unknown"),
        "stars": info.get("stargazers_count", 0),
        "forks": info.get("forks_count", 0),
        "open_issues": info.get("open_issues_count", 0),
        "size_kb": size_kb,
        "archived": archived,
        "created_at": info.get("created_at", "N/A")[:10],
        "pushed_at": info.get("pushed_at", "N/A")[:10],
        "latest_commit_days_ago": latest_commit_days,
        "releases_12m": release_count_12m,
        "contributor_count": contributor_count,
        "default_branch": default_branch,
        "topics": info.get("topics", []),
        "dependency_files": detected_deps,
        "has_security_policy": has_security_policy,
        "has_ci": has_ci,
        "has_sast": has_sast,
        "has_branch_protection": has_branch_protection,
        "requires_pr_review": requires_pr_review,
        "has_dependabot": has_dependabot,
        "has_renovate": has_renovate,
        "signed_commits_ratio": signed_ratio,
        "binary_assets": binary_assets,
    }

    # Concerns & recommendations
    concerns = []
    recs = []

    if archived:
        concerns.append("Repository is archived. Consider alternatives.")
        recs.append("Search for actively maintained forks or replacement libraries")

    if license_spdx in ("GPL-2.0", "GPL-3.0", "AGPL-3.0"):
        concerns.append(f"License is {license_spdx}. Check compatibility with your project.")
        recs.append("Review with legal/compliance team before distribution")
    if license_spdx == "NOASSERTION":
        concerns.append("License could not be detected by GitHub. Review the LICENSE file manually.")
        recs.append("Read LICENSE file and confirm compatibility before adoption")

    if latest_commit_days is not None and latest_commit_days > 730:
        concerns.append(f"Last commit was {latest_commit_days} days ago. Project appears unmaintained.")
        recs.append("Check for community forks or evaluate replacement options")
    elif latest_commit_days is not None and latest_commit_days > 365:
        concerns.append(f"Last commit was {latest_commit_days} days ago. Project may be unmaintained.")
        recs.append("Monitor for activity or prepare migration plan")

    if contributor_count is not None and contributor_count <= 1:
        concerns.append("Single contributor. Bus factor risk: if maintainer stops, project may stall.")
        recs.append("Evaluate fork-ability and internal maintenance capability")

    if not has_security_policy:
        concerns.append("No SECURITY.md. If you find a vulnerability, there is no documented disclosure process.")
        recs.append("Consider sending a security inquiry to maintainers before adoption")

    if binary_assets:
        concerns.append(f"Release contains binary artifacts: {', '.join(binary_assets)}. Verify provenance if used in production.")
        recs.append("Build from source or verify cryptographic signatures")

    if not has_dep_update_tool:
        concerns.append("No automated dependency update tool detected. Transitive vulnerabilities may go unnoticed.")
        recs.append("Set up Dependabot or Renovate in your own repo to monitor transitive deps")

    if not has_sast:
        concerns.append("No SAST / CodeQL workflow detected.")
        recs.append("Run manual security review or static analysis before production use")

    if result.total_score < 50:
        concerns.append(f"Overall score {result.total_score:.1f}/100 (Grade {result.grade})  -  significant concerns.")
        recs.append("Consider whether the functionality justifies the risk")

    result.concerns = concerns
    result.recommendations = recs
    return result


# ── Output formatters ────────────────────────────────────────────────────────

def render_markdown(result: EvalResult) -> str:
    lines = [
        f"# OSS Evaluation: {result.owner}/{result.repo}",
        "",
        f"- **URL**: {result.url}",
        f"- **Overall Score**: **{result.total_score:.1f} / 100**",
        f"- **Grade**: **{result.grade}**",
        "",
        "## Score Breakdown",
        "",
        "| Dimension | Weight | Raw Score | Weighted |",
        "|-----------|--------|-----------|----------|",
    ]
    for d in result.dimensions:
        lines.append(f"| {d.name} | {d.weight}% | {d.score:.0f}/100 | {d.weighted():.1f} |")
    lines.append("")

    for d in result.dimensions:
        lines.extend([f"### {d.name} ({d.weight}%)", ""])
        for detail in d.details:
            lines.append(f"- {detail}")
        lines.append("")

    lines.extend(["## Security & Governance Checks", ""])
    r = result.raw_data
    checks = [
        ("Security Policy (SECURITY.md)", r.get("has_security_policy")),
        ("CI Workflows", r.get("has_ci")),
        ("SAST / CodeQL", r.get("has_sast")),
        ("Branch Protection", r.get("has_branch_protection")),
        ("PR Review Required", r.get("requires_pr_review")),
        ("Dependabot", r.get("has_dependabot")),
        ("Renovate", r.get("has_renovate")),
        ("Signed Commits (last 10)", f"{r.get('signed_commits_ratio', 0):.0%}"),
        ("Binary Assets in Latest Release", ", ".join(r.get("binary_assets", [])) or "None"),
    ]
    for label, value in checks:
        if isinstance(value, bool):
            val_str = "Yes" if value else "No"
        else:
            val_str = str(value)
        lines.append(f"- **{label}**: {val_str}")
    lines.append("")

    if result.concerns:
        lines.extend(["## Concerns", ""])
        for c in result.concerns:
            lines.append(f"- {c}")
        lines.append("")

    if result.recommendations:
        lines.extend(["## Recommendations", ""])
        for r_ in result.recommendations:
            lines.append(f"- [ ] {r_}")
        lines.append("")

    lines.extend([
        "## Next Steps",
        "",
        "- [ ] Run `oss_security.py` for CVE and SBOM analysis",
        "- [ ] Run `oss_quickstart.py` for a local smoke test",
        "- [ ] Generate adapter layer with `oss_integrate.py`",
        "- [ ] Record decision in `ADOPTED_LIBS.md` or `TECH_DEBT.md`",
        "",
    ])

    return "\n".join(lines)


def render_json(result: EvalResult) -> str:
    payload = {
        "owner": result.owner,
        "repo": result.repo,
        "url": result.url,
        "total_score": round(result.total_score, 1),
        "grade": result.grade,
        "dimensions": [
            {
                "name": d.name,
                "weight": d.weight,
                "raw_score": round(d.score, 1),
                "weighted": round(d.weighted(), 1),
                "details": d.details,
            }
            for d in result.dimensions
        ],
        "raw_data": result.raw_data,
        "concerns": result.concerns,
        "recommendations": result.recommendations,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Evaluate an open-source project (v2, GitHub + GitLab)")
    parser.add_argument("url", help="Repository URL (GitHub or GitLab)")
    parser.add_argument("--output", "-o", help="Write evaluation to file")
    parser.add_argument("--token", help="Personal access token for API rate limits")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    parser.add_argument("--no-cache", action="store_true", help="Skip local cache and always fetch from API")
    parser.add_argument("--offline", action="store_true", help="Offline mode: use cache only, no network requests")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print detailed progress and API stats")
    parser.add_argument("--gitlab-url", help="Base URL for self-hosted GitLab instance")
    parser.add_argument("--clear-cache", action="store_true", help="Clear local cache and exit")
    args = parser.parse_args()

    from oss_cache import clear as cache_clear
    if args.clear_cache:
        removed = cache_clear()
        print(f"Cache cleared: {removed} entries removed", file=sys.stderr)
        sys.exit(0)

    try:
        platform, host, owner, repo = parse_repo_url(args.url)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    token = resolve_token(platform, args.token)
    adapter = create_adapter(args.url, token, gitlab_url=args.gitlab_url, use_cache=not args.no_cache, offline=args.offline)

    if args.verbose:
        reset_api_stats()

    print(f"Evaluating {owner}/{repo} ...", file=sys.stderr)
    start = time.time()

    try:
        result = evaluate(owner, repo, args.url, token, use_cache=not args.no_cache, offline=args.offline, adapter=adapter)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    elapsed = time.time() - start
    print(f"Done in {elapsed:.1f}s", file=sys.stderr)

    if args.verbose:
        print_api_stats()

    output = render_json(result) if args.json else render_markdown(result)
    print(output)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"\nSaved to: {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()

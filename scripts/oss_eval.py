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
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from oss_platform import parse_repo_url, create_adapter, resolve_token, reset_api_stats, print_api_stats
from oss_scoring import (
    GRADE_THRESHOLDS,
    ScoreDimension,
    calc_grade,
    days_since,
    score_activity,
    score_community,
    score_governance,
    score_license,
    score_risk,
)


def fmt_date(iso: str | None) -> str:
    if not iso:
        return "N/A"
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    days = (datetime.now(timezone.utc) - (dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt)).days
    return f"{iso[:10]} ({days} days ago)"


# ── Scoring dimensions ───────────────────────────────────────────────────────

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
    evidence: dict[str, Any] = field(default_factory=dict)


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

    workflows = adapter.fetch_workflows()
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
    license_spdx = (info.get("license") or {}).get("spdx_id") or "NOASSERTION"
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
        concerns.append("SECURITY.md was not detected; the file or metadata may be unavailable.")
        recs.append("Check the project's published security disclosure channel if needed")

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
    result.evidence = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "offline": bool(getattr(adapter, "offline", offline)),
        "cache_enabled": bool(getattr(adapter, "use_cache", use_cache)),
        "method": "repository metadata heuristics; not a vulnerability scan",
    }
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
        "## Optional Follow-up",
        "",
        "Choose only the check needed for the requested decision; a health score is not a security verdict.",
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
        "evidence": result.evidence,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def render_summary(result: EvalResult) -> str:
    """Keep decisive warnings while omitting raw metadata and dimension details."""
    payload = {"url": result.url, "total_score": round(result.total_score, 1),
               "grade": result.grade, "concerns": result.concerns,
               "recommendations": result.recommendations, "evidence": result.evidence}
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Evaluate an open-source project (v2, GitHub + GitLab)")
    parser.add_argument("url", help="Repository URL (GitHub or GitLab)")
    from oss_common import add_common_args, validate_output_args
    add_common_args(parser)
    args = parser.parse_args()
    validate_output_args(parser, args)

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

    from oss_common import write_output
    output = render_json(result) if args.json or args.summary else render_markdown(result)
    write_output(output, args.output, quiet=args.quiet,
                 stdout_text=render_summary(result) if args.summary else None)


if __name__ == '__main__':
    import oss_cli
    sys.argv.insert(1, 'eval')
    oss_cli.main()

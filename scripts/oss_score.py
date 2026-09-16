#!/usr/bin/env python3
"""
oss_score.py: 可定制权重的开源项目评分引擎。

支持从 oss_eval.py v2 的 JSON 输出重新计算分数，或独立运行。
可调整维度权重、添加自定义评分规则、批量处理多个项目。

用法:
    # 从 eval JSON 重新评分（调整权重）
    python oss_score.py --from-eval eval.json --weights "Activity:30,Community:15,Risk:20"

    # 独立评估一个仓库
    python oss_score.py https://github.com/axios/axios --weights "License:20,Activity:20"

    # 批量评分（从文件读取 URL 列表）
    python oss_score.py --batch urls.txt --output scores.md

    # 只输出 JSON
    python oss_score.py https://github.com/axios/axios --json
"""

import argparse
import json
import sys
from datetime import datetime, timezone

from oss_platform import parse_repo_url, create_adapter, resolve_token, reset_api_stats, print_api_stats
from oss_scoring import (
    ScoreDimension, calc_grade,
    score_license, score_activity, score_community,
    score_governance, score_risk,
    days_since,
)
from oss_eval import (
    EvalResult,
    render_markdown, render_json, render_summary,
)


DEFAULT_WEIGHTS = {
    "License": 15,
    "Activity": 25,
    "Community": 20,
    "Governance": 25,
    "Risk": 15,
}


PRESETS = {
    "default": dict(DEFAULT_WEIGHTS),
    "enterprise": {"License": 20, "Activity": 15, "Community": 15, "Governance": 30, "Risk": 20},
    "startup": {"License": 10, "Activity": 35, "Community": 25, "Governance": 15, "Risk": 15},
}


def parse_weights(s: str) -> dict[str, int]:
    """Parse weight string like 'Activity:30,Community:15'."""
    weights = dict(DEFAULT_WEIGHTS)
    if not s:
        return weights
    for part in s.split(","):
        part = part.strip()
        if ":" not in part:
            continue
        name, val = part.split(":", 1)
        name = name.strip()
        val = int(val.strip())
        if name in weights:
            weights[name] = val
    # Normalize to 100
    total = sum(weights.values())
    if total != 100:
        weights = {k: int(round(v / total * 100)) for k, v in weights.items()}
        # Ensure sum is exactly 100
        diff = 100 - sum(weights.values())
        if diff != 0:
            # Adjust largest weight
            max_key = max(weights, key=weights.get)
            weights[max_key] += diff
    return weights


def evaluate_with_weights(owner: str, repo: str, url: str, token: str | None, weights: dict[str, int], use_cache: bool = True, offline: bool = False, adapter=None) -> EvalResult:
    """Run full evaluation with custom weights."""
    if adapter is None:
        adapter = create_adapter(url, token, use_cache=use_cache, offline=offline)

    info = adapter.fetch_repo_info()
    if info is None:
        raise RuntimeError(f"Could not fetch repo info for {owner}/{repo}")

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

    contributors_page = adapter.fetch_contributors(per_page=100)
    contributor_count = len(contributors_page) if contributors_page and isinstance(contributors_page, list) else None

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

    binary_assets = []
    if releases and isinstance(releases, list) and len(releases) > 0:
        assets = releases[0].get("assets", [])
        binary_exts = (".exe", ".dll", ".so", ".dylib", ".wasm", ".bin", ".a", ".lib")
        binary_assets = [a["name"] for a in assets if a["name"].lower().endswith(binary_exts)]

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

    # GitLab Risk downgrade
    if not adapter.has_security_advisories():
        dim_risk.score = max(0, dim_risk.score - 10)
        dim_risk.details.append("Platform lacks Security Advisories (GitLab) (-10)")

    # Apply custom weights
    name_to_dim = {
        "License": dim_license,
        "Activity": dim_activity,
        "Community": dim_community,
        "Governance": dim_governance,
        "Risk": dim_risk,
    }

    for name, dim in name_to_dim.items():
        dim.weight = weights.get(name, DEFAULT_WEIGHTS[name])

    result = EvalResult(owner=owner, repo=repo, url=url)
    result.dimensions = list(name_to_dim.values())
    result.total_score = sum(d.weighted() for d in result.dimensions)
    result.grade = calc_grade(result.total_score)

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

    # Concerns
    concerns = []
    recs = []
    if archived:
        concerns.append("Repository is archived. Consider alternatives.")
    if license_spdx in ("GPL-2.0", "GPL-3.0", "AGPL-3.0"):
        concerns.append(f"License is {license_spdx}. Check compatibility with your project.")
    if license_spdx == "NOASSERTION":
        concerns.append("License could not be detected by GitHub. Review the LICENSE file manually.")
    if latest_commit_days is not None and latest_commit_days > 365:
        concerns.append(f"Last commit was {latest_commit_days} days ago. Project may be unmaintained.")
    if contributor_count is not None and contributor_count <= 1:
        concerns.append("Single contributor. Bus factor risk.")
    if not has_security_policy:
        concerns.append("No SECURITY.md.")
    if binary_assets:
        concerns.append(f"Release contains binary artifacts: {', '.join(binary_assets)}.")
    if not has_dep_update_tool:
        concerns.append("No automated dependency update tool detected.")
    if result.total_score < 50:
        concerns.append(f"Overall score {result.total_score:.1f}/100 (Grade {result.grade})  -  significant concerns.")

    result.concerns = concerns
    result.recommendations = recs
    result.evidence = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "offline": bool(getattr(adapter, "offline", offline)),
        "cache_enabled": bool(getattr(adapter, "use_cache", use_cache)),
        "method": "repository metadata heuristics; not a vulnerability scan",
    }
    return result


def reweight_from_eval(eval_json_path: str, weights: dict[str, int]) -> EvalResult:
    """Load oss_eval v2 JSON and recalculate with new weights."""
    with open(eval_json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data, dict) or not data.get("dimensions"):
        raise ValueError("Reweighting requires a full evaluation JSON with dimensions, not a summary")

    result = EvalResult(
        owner=data["owner"],
        repo=data["repo"],
        url=data["url"],
        raw_data=data.get("raw_data", {}),
        concerns=data.get("concerns", []),
        recommendations=data.get("recommendations", []),
        evidence={**data.get("evidence", {}), "reweighted_at": datetime.now(timezone.utc).isoformat(),
                  "repository_data_refreshed": False},
    )

    # Reconstruct dimensions from JSON and apply new weights
    for d_json in data.get("dimensions", []):
        dim = ScoreDimension(
            name=d_json["name"],
            weight=weights.get(d_json["name"], DEFAULT_WEIGHTS.get(d_json["name"], 20)),
            score=d_json.get("raw_score", d_json.get("score", 0)),
            details=d_json.get("details", []),
        )
        result.dimensions.append(dim)

    result.total_score = sum(d.weighted() for d in result.dimensions)
    result.grade = calc_grade(result.total_score)
    return result


def batch_evaluate(url_file: str, token: str | None, weights: dict[str, int], use_cache: bool = True, offline: bool = False, adapter=None, errors=None) -> list[EvalResult]:
    """Evaluate multiple repos from a text file (one URL per line)."""
    results = []
    with open(url_file, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]

    for url in urls:
        try:
            platform, host, owner, repo = parse_repo_url(url)
            print(f"Evaluating {owner}/{repo} ...", file=sys.stderr)
            adapter = create_adapter(url, token, use_cache=use_cache, offline=offline)
            result = evaluate_with_weights(owner, repo, url, token, weights, use_cache=use_cache, adapter=adapter)
            results.append(result)
        except Exception as e:
            if errors is not None:
                errors.append({"url": url, "error": str(e)})
            print(f"[ERROR] Failed to evaluate {url}: {e}", file=sys.stderr)
    return results


def render_batch_markdown(results: list[EvalResult]) -> str:
    lines = ["# Batch OSS Evaluation", ""]
    lines.append("| # | Repository | Score | Grade | License | Activity | Community | Governance | Risk |")
    lines.append("|---|------------|-------|-------|---------|----------|-----------|------------|------|")

    for i, r in enumerate(results, 1):
        dim_map = {d.name: d for d in r.dimensions}
        cols = [
            str(i),
            f"{r.owner}/{r.repo}",
            f"{r.total_score:.1f}",
            r.grade,
            f"{dim_map.get('License', ScoreDimension('License', 0)).score:.0f}",
            f"{dim_map.get('Activity', ScoreDimension('Activity', 0)).score:.0f}",
            f"{dim_map.get('Community', ScoreDimension('Community', 0)).score:.0f}",
            f"{dim_map.get('Governance', ScoreDimension('Governance', 0)).score:.0f}",
            f"{dim_map.get('Risk', ScoreDimension('Risk', 0)).score:.0f}",
        ]
        lines.append("| " + " | ".join(cols) + " |")

    lines.append("")
    for r in results:
        lines.append(f"## {r.owner}/{r.repo}  -  {r.total_score:.1f} ({r.grade})")
        lines.append("")
        if r.concerns:
            lines.append("**Concerns:**")
            for c in r.concerns:
                lines.append(f"- {c}")
            lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Customizable OSS scoring engine")
    parser.add_argument("url", nargs="?", help="Repository URL (GitHub or GitLab)")
    parser.add_argument("--from-eval", help="Path to oss_eval.py v2 JSON output to reweight")
    parser.add_argument("--weights", help="Custom weights, e.g. 'Activity:30,Community:15'")
    parser.add_argument("--preset", choices=sorted(PRESETS), default="default",
                        help="Preset weights: default, enterprise, or startup")
    parser.add_argument("--batch", help="File with one URL per line (GitHub or GitLab)")
    from oss_common import add_common_args, validate_output_args
    add_common_args(parser)
    args = parser.parse_args()
    validate_output_args(parser, args)
    if sum(bool(value) for value in (args.url, args.from_eval, args.batch)) > 1:
        parser.error("Choose one of URL, --from-eval, or --batch")
    batch_errors = []

    preset_weights = PRESETS.get(args.preset, {})
    weights = parse_weights(args.weights or "")
    if preset_weights:
        for k, v in preset_weights.items():
            if args.weights and k in args.weights:
                continue
            weights[k] = v
        total = sum(weights.values())
        if total != 100:
            weights = {k: int(round(v / total * 100)) for k, v in weights.items()}
            diff = 100 - sum(weights.values())
            if diff != 0:
                max_key = max(weights, key=weights.get)
                weights[max_key] += diff

    if args.from_eval:
        try:
            result = reweight_from_eval(args.from_eval, weights)
        except (ValueError, KeyError, OSError) as exc:
            parser.error(str(exc))
        output = render_json(result) if args.json or args.summary else render_markdown(result)
    elif args.batch:
        results = batch_evaluate(args.batch, args.token, weights, use_cache=not args.no_cache, offline=args.offline, errors=batch_errors)
        output = json.dumps(
            [json.loads(render_json(r)) for r in results],
            ensure_ascii=False, indent=2
        ) if args.json or args.summary else render_batch_markdown(results)
    elif args.url:
        try:
            platform, host, owner, repo = parse_repo_url(args.url)
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
        token = resolve_token(platform, args.token)
        adapter = create_adapter(args.url, token, gitlab_url=args.gitlab_url, use_cache=not args.no_cache, offline=args.offline)
        if args.verbose:
            reset_api_stats()
        result = evaluate_with_weights(owner, repo, args.url, token, weights, use_cache=not args.no_cache, offline=args.offline, adapter=adapter)
        if args.verbose:
            print_api_stats()
        output = render_json(result) if args.json or args.summary else render_markdown(result)
    else:
        parser.print_help()
        sys.exit(1)

    from oss_common import write_output
    summary = None
    batch_status = "error" if args.batch and not results else "partial" if batch_errors else "ok"
    if batch_errors:
        if args.json or args.summary:
            output = json.dumps({"status": batch_status,
                                 "results": [json.loads(render_json(r)) for r in results],
                                 "errors": batch_errors}, ensure_ascii=False, indent=2)
        else:
            output += "\n\n## Unavailable repositories\n" + "\n".join(
                f"- {entry['url']}: {entry['error']}" for entry in batch_errors)
    if args.summary:
        summary = json.dumps({"status": batch_status,
                              "results": [json.loads(render_summary(r)) for r in results],
                              "errors": batch_errors}, ensure_ascii=False) if args.batch else render_summary(result)
    write_output(output, args.output, quiet=args.quiet, stdout_text=summary)
    if batch_errors:
        sys.exit(1)

if __name__ == '__main__':
    import oss_cli
    sys.argv.insert(1, 'score')
    oss_cli.main()

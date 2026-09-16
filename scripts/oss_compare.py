#!/usr/bin/env python3
"""
oss_compare.py: 多开源项目并行对比工具。

自动评估多个 GitHub 仓库，生成对比表格和推荐建议。

用法:
    # 命令行指定多个仓库
    python oss_compare.py https://github.com/axios/axios https://github.com/sindresorhus/got https://github.com/nodejs/undici --output compare.md

    # 从文件读取 URL 列表
    python oss_compare.py --from-file urls.txt --output compare.md --token ghp_xxx

    # JSON 输出（便于后续自动化处理）
    python oss_compare.py --from-file urls.txt --json --output compare.json

    # 指定对比维度权重
    python oss_compare.py --from-file urls.txt --weights "Activity:30,Community:20"

    # 自动推荐最佳选项
    python oss_compare.py --from-file urls.txt --recommend --top 3
"""

import argparse
import csv
import io
import json
import sys
import time
from dataclasses import dataclass, field
from typing import Any

# Reuse oss_eval v2 scoring logic
from oss_platform import parse_repo_url, create_adapter, resolve_token, reset_api_stats, print_api_stats
from oss_eval import EvalResult, ScoreDimension


@dataclass
class ComparisonResult:
    results: list[EvalResult]
    weights: dict[str, int]
    recommendations: list[dict[str, Any]]
    errors: list[dict[str, str]] = field(default_factory=list)


def evaluate_repo(owner: str, repo: str, url: str, token: str | None, use_cache: bool = True, offline: bool = False, adapter=None, weights=None) -> EvalResult:
    """Full evaluation (simplified inline to avoid circular import issues with oss_score)."""
    from oss_score import evaluate_with_weights, DEFAULT_WEIGHTS
    return evaluate_with_weights(owner, repo, url, token, DEFAULT_WEIGHTS if weights is None else weights, use_cache=use_cache, offline=offline, adapter=adapter)


def rank_results(results: list[EvalResult]) -> list[EvalResult]:
    """Sort by total score descending."""
    return sorted(results, key=lambda r: r.total_score, reverse=True)


def generate_recommendations(results: list[EvalResult], top_n: int = 3) -> list[dict[str, Any]]:
    """Generate actionable recommendations based on comparison."""
    ranked = rank_results(results)
    recs = []

    if not ranked:
        return recs

    best = ranked[0]
    recs.append({
        "type": "best_overall",
        "repo": f"{best.owner}/{best.repo}",
        "score": round(best.total_score, 1),
        "grade": best.grade,
        "reason": f"Highest total score ({best.total_score:.1f}, Grade {best.grade}) across all dimensions.",
    })

    # Find best in each dimension
    dim_names = ["License", "Activity", "Community", "Governance", "Risk"]
    for dim_name in dim_names:
        best_dim = max(ranked, key=lambda r: next((d.score for d in r.dimensions if d.name == dim_name), 0))
        dim_score = next((d.score for d in best_dim.dimensions if d.name == dim_name), 0)
        recs.append({
            "type": f"best_{dim_name.lower()}",
            "repo": f"{best_dim.owner}/{best_dim.repo}",
            "dimension": dim_name,
            "score": round(dim_score, 1),
            "reason": f"Best {dim_name} score ({dim_score:.0f}/100).",
        })

    # Flag any with critical concerns
    for r in ranked:
        critical = [c for c in r.concerns if "archived" in c.lower() or "unmaintained" in c.lower() or "GPL" in c]
        if critical:
            recs.append({
                "type": "avoid",
                "repo": f"{r.owner}/{r.repo}",
                "score": round(r.total_score, 1),
                "grade": r.grade,
                "reason": "Critical concerns: " + "; ".join(critical[:2]),
            })

    # Diversity consideration
    if len(ranked) >= 2:
        best_community = next((r for r in ranked if any(d.name == "Community" and d.score >= 80 for d in r.dimensions)), None)
        if best_community and best_community.total_score < best.total_score - 15:
            recs.append({
                "type": "alternative",
                "repo": f"{best_community.owner}/{best_community.repo}",
                "score": round(best_community.total_score, 1),
                "grade": best_community.grade,
                "reason": "Strong community (diversity + adoption) despite lower overall score. Consider if long-term maintenance is priority.",
            })

    return recs[:top_n + 5]


def render_comparison_markdown(comp: ComparisonResult, verbose: bool = False) -> str:
    ranked = rank_results(comp.results)
    lines = [
        "# OSS Project Comparison",
        "",
        f"**Compared**: {len(comp.results)} projects",
        f"**Weights**: {', '.join(f'{k}={v}%' for k, v in comp.weights.items())}",
        "",
        "## Summary Ranking",
        "",
        "| Rank | Project | Score | Grade | License | Activity | Community | Governance | Risk | Concerns |",
        "|------|---------|-------|-------|---------|----------|-----------|------------|------|----------|",
    ]

    for i, r in enumerate(ranked, 1):
        dim_map = {d.name: d for d in r.dimensions}
        concern_count = len(r.concerns)
        concern_badge = "None" if concern_count == 0 else f"{concern_count} warning(s)"

        cols = [
            str(i),
            f"[{r.owner}/{r.repo}]({r.url})",
            f"**{r.total_score:.1f}**",
            r.grade,
            f"{dim_map.get('License', ScoreDimension('License', 0)).score:.0f}",
            f"{dim_map.get('Activity', ScoreDimension('Activity', 0)).score:.0f}",
            f"{dim_map.get('Community', ScoreDimension('Community', 0)).score:.0f}",
            f"{dim_map.get('Governance', ScoreDimension('Governance', 0)).score:.0f}",
            f"{dim_map.get('Risk', ScoreDimension('Risk', 0)).score:.0f}",
            concern_badge,
        ]
        lines.append("| " + " | ".join(cols) + " |")

    if comp.errors:
        lines.extend(["", "## Unavailable repositories", ""])
        lines.extend(f"- {entry['url']}: {entry['error']}" for entry in comp.errors)
    if not ranked:
        return "\n".join(lines)
    lines.extend(["", "## Recommendations", ""])
    for rec in comp.recommendations:
        icon = {
            "best_overall": "🏆",
            "best_license": "📜",
            "best_activity": "⚡",
            "best_community": "👥",
            "best_governance": "🛡️",
            "best_risk": "✅",
            "avoid": "⚠️",
            "alternative": "💡",
        }.get(rec["type"], "•")
        lines.append(f"{icon} **{rec['repo']}**  -  {rec['reason']} (Score: {rec.get('score', 'N/A')}, Grade: {rec.get('grade', 'N/A')})")

    lines.extend(["", "## Decision Matrix", ""])
    lines.append("| Criterion | Weight | " + " | ".join(f"{r.owner}/{r.repo}" for r in ranked) + " |")
    sep = "|-----------|--------|" + "|".join("---------" for _ in ranked) + "|"
    lines.append(sep)

    for dim_name in ["License", "Activity", "Community", "Governance", "Risk"]:
        row = [dim_name, f"{comp.weights.get(dim_name, 20)}%"]
        for r in ranked:
            dim = next((d for d in r.dimensions if d.name == dim_name), None)
            if dim:
                marker = "✅" if dim.score >= 70 else "⚠️" if dim.score >= 50 else "❌"
                row.append(f"{marker} {dim.score:.0f}")
            else:
                row.append("N/A")
        lines.append("| " + " | ".join(row) + " |")

    # Total row
    row = ["**Total**", "100%"]
    for r in ranked:
        row.append(f"**{r.total_score:.1f} ({r.grade})**")
    lines.append("| " + " | ".join(row) + " |")

    if verbose:
        for r in ranked:
            lines.extend(["", f"## Details: {r.owner}/{r.repo}", ""])
            lines.append(f"**Score**: {r.total_score:.1f} / 100  |  **Grade**: {r.grade}")
            lines.append("")
            for d in r.dimensions:
                lines.append(f"### {d.name} ({d.weight}%): {d.score:.0f}/100")
                for detail in d.details:
                    lines.append(f"- {detail}")
                lines.append("")
            if r.concerns:
                lines.append("**Concerns:**")
                for c in r.concerns:
                    lines.append(f"- {c}")
                lines.append("")

    lines.extend(["", "---", "", "*Generated by oss_compare.py*"])
    return "\n".join(lines)


def render_comparison_json(comp: ComparisonResult) -> str:
    payload = {
        "status": "error" if not comp.results and comp.errors else "partial" if comp.errors else "ok",
        "errors": comp.errors,
        "weights": comp.weights,
        "count": len(comp.results),
        "ranking": [
            {
                "rank": i + 1,
                "owner": r.owner,
                "repo": r.repo,
                "url": r.url,
                "total_score": round(r.total_score, 1),
                "grade": r.grade,
                "dimensions": [
                    {
                        "name": d.name,
                        "weight": d.weight,
                        "raw_score": round(d.score, 1),
                        "weighted": round(d.weighted(), 1),
                    }
                    for d in r.dimensions
                ],
                "concerns": r.concerns,
            }
            for i, r in enumerate(rank_results(comp.results))
        ],
        "recommendations": comp.recommendations,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def render_comparison_csv(comp: ComparisonResult) -> str:
    ranked = rank_results(comp.results)
    fieldnames = [
        "rank",
        "owner",
        "repo",
        "url",
        "total_score",
        "grade",
        "license",
        "activity",
        "community",
        "governance",
        "risk",
        "concern_count",
        "concerns",
    ]
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames, lineterminator="\n")
    writer.writeheader()

    for rank, result in enumerate(ranked, 1):
        dim_map = {d.name: d for d in result.dimensions}
        writer.writerow({
            "rank": rank,
            "owner": result.owner,
            "repo": result.repo,
            "url": result.url,
            "total_score": f"{result.total_score:.1f}",
            "grade": result.grade,
            "license": _format_dim_score(dim_map, "License"),
            "activity": _format_dim_score(dim_map, "Activity"),
            "community": _format_dim_score(dim_map, "Community"),
            "governance": _format_dim_score(dim_map, "Governance"),
            "risk": _format_dim_score(dim_map, "Risk"),
            "concern_count": len(result.concerns),
            "concerns": " | ".join(result.concerns),
        })

    for entry in comp.errors:
        writer.writerow({"url": entry["url"], "grade": "UNKNOWN", "concern_count": 1,
                         "concerns": entry["error"]})
    return buffer.getvalue()


def _format_dim_score(dim_map: dict[str, ScoreDimension], name: str) -> str:
    dim = dim_map.get(name)
    return "" if dim is None else f"{dim.score:.1f}"


def main():
    parser = argparse.ArgumentParser(description="Compare multiple open-source projects")
    parser.add_argument("urls", nargs="*", help="GitHub repository URLs")
    parser.add_argument("--from-file", help="File with one URL per line")
    parser.add_argument("--token", help="GitHub personal access token")
    parser.add_argument("--weights", help="Custom weights, e.g. 'Activity:30,Community:15'")
    from oss_common import add_output_args, validate_output_args
    add_output_args(parser)
    parser.add_argument("--json", action="store_true", help="Output JSON (alias for --format json)")
    parser.add_argument("--format", choices=("markdown", "json", "csv"), help="Output format")
    parser.add_argument("--recommend", action="store_true", help="Include recommendation analysis")
    parser.add_argument("--top", type=int, default=3, help="Number of top recommendations")
    parser.add_argument("--verbose", action="store_true", help="Include detailed per-repo breakdown")
    parser.add_argument("--offline", action="store_true", help="Offline mode: use cache only")
    parser.add_argument("--no-cache", action="store_true", help="Skip local cache and always fetch from GitHub API")
    args = parser.parse_args()
    validate_output_args(parser, args)

    if args.json and args.format and args.format != "json":
        parser.error("--json cannot be combined with --format other than json")
    output_format = "json" if args.json else (args.format or "markdown")

    # Collect URLs
    urls = []
    if args.from_file:
        with open(args.from_file, "r", encoding="utf-8") as f:
            urls = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]
    urls.extend(args.urls)

    if not urls:
        parser.print_help()
        sys.exit(1)

    # Parse weights
    from oss_score import parse_weights, DEFAULT_WEIGHTS
    weights = parse_weights(args.weights or "")

    # Evaluate all
    results = []
    errors = []
    if args.verbose:
        reset_api_stats()

    for url in urls:
        try:
            platform, host, owner, repo = parse_repo_url(url)
            print(f"Evaluating {owner}/{repo} ...", file=sys.stderr)
            token = resolve_token(platform, args.token)
            adapter = create_adapter(url, token, use_cache=not args.no_cache, offline=args.offline)
            result = evaluate_repo(owner, repo, url, token, use_cache=not args.no_cache, offline=args.offline, adapter=adapter, weights=weights)
            results.append(result)
            time.sleep(0.5)
        except Exception as e:
            errors.append({"url": url, "error": str(e)})
            print(f"[ERROR] {url}: {e}", file=sys.stderr)

    if not results:
        print("No projects could be evaluated.", file=sys.stderr)

    # Generate recommendations
    recs = []
    if args.recommend:
        recs = generate_recommendations(results, top_n=args.top)

    comp = ComparisonResult(results=results, weights=weights, recommendations=recs, errors=errors)

    if args.verbose:
        print_api_stats()

    from oss_common import write_output
    if output_format == "json":
        output = render_comparison_json(comp)
    elif output_format == "csv":
        output = render_comparison_csv(comp)
    else:
        output = render_comparison_markdown(comp, verbose=args.verbose)
    if errors and output_format == "markdown":
        output = "Incomplete comparison: some repositories could not be evaluated.\n\n" + output
    write_output(output, args.output, quiet=args.quiet)
    if errors:
        sys.exit(1)

if __name__ == '__main__':
    import oss_cli
    sys.argv.insert(1, 'compare')
    oss_cli.main()

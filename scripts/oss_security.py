#!/usr/bin/env python3
"""
oss_security.py v2: 开源项目安全审计脚本（增强版）

新增功能:
    - 指数退避重试机制 (exponential backoff)
    - 批量 OSV CVE 查询
    - 更精确的错误分类与汇总
    - Windows / 多包管理器兼容

用法:
    python oss_security.py github <owner>/<repo> [--token ghp_xxx]
    python oss_security.py pypi <package-name> [--version x.y.z]
    python oss_security.py npm <package-name> [--version x.y.z]
    python oss_security.py sbom <path-to-project> [--pm pip|npm|cargo|pnpm|yarn|uv]
    python oss_security.py batch-osv <ecosystem> pkg1 pkg2 pkg3 ...

示例:
    python oss_security.py github axios/axios
    python oss_security.py batch-osv pypi requests urllib3 certifi
    python oss_security.py sbom . --pm npm
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from typing import Any

from oss_platform import resolve_token


def safe_print(*args, sep: str = " ", end: str = "\n", file=None) -> None:
    """Print report text without crashing on non-UTF Windows consoles."""
    stream = file or sys.stdout
    text = sep.join(str(arg) for arg in args) + end
    try:
        stream.write(text)
    except UnicodeEncodeError:
        encoding = getattr(stream, "encoding", None) or "utf-8"
        stream.write(text.encode(encoding, errors="replace").decode(encoding))


# ── Retry logic ──────────────────────────────────────────────────────────────

def api_get(
    url: str,
    headers: dict | None = None,
    timeout: int = 20,
    retries: int = 3,
    backoff: float = 1.5,
) -> dict | list | None:
    """HTTP GET with exponential backoff retry."""
    req_headers = dict(headers or {})
    last_err = None
    for attempt in range(retries):
        req = urllib.request.Request(url, headers=req_headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code == 404:
                return None
            if e.code in (429, 403, 502, 503, 504):
                wait = backoff ** attempt
                print(f"[WARN] HTTP {e.code} for {url}, retrying in {wait:.1f}s (attempt {attempt+1}/{retries})", file=sys.stderr)
                time.sleep(wait)
                continue
            print(f"[WARN] HTTP {e.code} for {url}", file=sys.stderr)
            return None
        except Exception as e:
            last_err = e
            wait = backoff ** attempt
            print(f"[WARN] Error fetching {url}: {e}, retrying in {wait:.1f}s", file=sys.stderr)
            time.sleep(wait)

    print(f"[ERROR] Failed after {retries} attempts: {last_err}", file=sys.stderr)
    return None


def api_post(
    url: str,
    data: bytes,
    headers: dict | None = None,
    timeout: int = 20,
    retries: int = 3,
    backoff: float = 1.5,
) -> dict | list | None:
    """HTTP POST with exponential backoff retry."""
    req_headers = dict(headers or {})
    last_err = None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=data, headers=req_headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code}"
            if e.code == 404:
                return None
            if e.code in (429, 403, 502, 503, 504):
                wait = backoff ** attempt
                print(f"[WARN] POST HTTP {e.code}, retrying in {wait:.1f}s", file=sys.stderr)
                time.sleep(wait)
                continue
            print(f"[WARN] POST HTTP {e.code}", file=sys.stderr)
            return None
        except Exception as e:
            # Exception strings may contain request URLs, headers, or credentials.
            last_err = type(e).__name__
            wait = backoff ** attempt
            print(f"[WARN] POST failed ({last_err}), retrying in {wait:.1f}s", file=sys.stderr)
            time.sleep(wait)

    print(f"[ERROR] POST failed after {retries} attempts: {last_err}", file=sys.stderr)
    return None


# ── OSV batch queries ────────────────────────────────────────────────────────

def query_osv_batch(ecosystem: str, packages: list[tuple[str, str | None]]) -> dict[str, Any]:
    """Query packages serially, retaining failures and separate version results.

    This helper uses /query to retain full vulnerability records. OSV's
    /querybatch returns abbreviated records and is not used here.
    """
    results = []
    for pkg_name, version in packages:
        results.append(query_osv_single(pkg_name, ecosystem, version))
        time.sleep(0.3)  # Be polite to OSV
    failures = sum(result["status"] == "error" for result in results)
    return {
        "status": "ok" if not failures else "error" if failures == len(results) else "partial",
        "ecosystem": ecosystem,
        "results": results,
    }


def query_osv_single(package: str, ecosystem: str, version: str | None = None) -> dict[str, Any]:
    """Return explicit query status; a failed query has no vulnerability verdict."""
    payload = {"package": {"name": package, "ecosystem": ecosystem}}
    if version:
        payload["version"] = version

    result = {
        "status": "error",
        "ecosystem": ecosystem,
        "package": package,
        "version": version,
        "vulnerabilities": None,
        "error": None,
    }
    seen_tokens = set()
    seen_ids = set()
    for _ in range(100):
        data = api_post(
            "https://api.osv.dev/v1/query",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            timeout=20,
            retries=3,
        )
        if data is None:
            result["error"] = {"code": "query_failed", "message": "OSV request failed; vulnerability status is unknown or incomplete."}
            return result

        # Empty {} and token-only pages are documented OSV responses. A page
        # token means the query is unfinished even when this page has no vulns.
        vulns = data.get("vulns", []) if isinstance(data, dict) else None
        next_token = data.get("next_page_token", "") if isinstance(data, dict) else ""
        if (
            not isinstance(data, dict)
            or (data and not ("vulns" in data or "next_page_token" in data))
            or "error" in data
            or not isinstance(next_token, str)
            or not isinstance(vulns, list)
            or any(not isinstance(v, dict) or not isinstance(v.get("id"), str) or not v["id"] for v in vulns)
        ):
            result["error"] = {"code": "invalid_response", "message": "OSV returned an invalid response; vulnerability status is unknown or incomplete."}
            return result

        if result["vulnerabilities"] is None:
            result["vulnerabilities"] = []
        for vuln in vulns:
            if vuln["id"] not in seen_ids:
                result["vulnerabilities"].append(vuln)
                seen_ids.add(vuln["id"])
        if not next_token:
            result["status"] = "ok"
            return result
        if next_token in seen_tokens:
            break
        seen_tokens.add(next_token)
        payload["page_token"] = next_token

    result["error"] = {"code": "incomplete_response", "message": "OSV pagination repeated or exceeded 100 pages; vulnerability results are incomplete."}
    return result


# ── Vulnerability classification ─────────────────────────────────────────────

def classify_severity(vuln: dict) -> str:
    """Extract or infer severity from OSV vuln record."""
    # Try CVSS first
    db_specific = vuln.get("database_specific") or {}
    severity = db_specific.get("severity", "") if isinstance(db_specific, dict) else ""
    severity = severity.upper() if isinstance(severity, str) else ""
    if severity in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        return severity

    # Try severity array
    severities = vuln.get("severity") or []
    for sev in severities if isinstance(severities, list) else []:
        if isinstance(sev, dict):
            score = sev.get("score", "")
            if isinstance(score, str):
                if "CRITICAL" in score.upper():
                    return "CRITICAL"
                if "HIGH" in score.upper():
                    return "HIGH"
                if "MEDIUM" in score.upper():
                    return "MEDIUM"
                if "LOW" in score.upper():
                    return "LOW"

    return "UNKNOWN"


def summarize_vulns(vulns: list[dict]) -> dict[str, Any]:
    """Summarize vulnerability list with severity breakdown."""
    counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0}
    cve_list = []

    for v in vulns:
        sev = classify_severity(v)
        counts[sev] = counts.get(sev, 0) + 1

        aliases = v.get("aliases") or []
        aliases = aliases if isinstance(aliases, list) else []
        cve_id = next((a for a in aliases if isinstance(a, str) and a.startswith("CVE-")), v.get("id", "N/A"))
        cve_list.append({
            "id": cve_id,
            "severity": sev,
            "summary": v.get("summary", "No summary"),
            "published": v.get("published", ""),
        })

    return {
        "total": len(vulns),
        "counts": counts,
        "cves": cve_list,
        "has_critical": counts["CRITICAL"] > 0,
        "has_high": counts["HIGH"] > 0,
    }


# ── GitHub security checks ───────────────────────────────────────────────────

def check_github_security(owner: str, repo: str, token: str | None = None) -> dict[str, Any]:
    """Check GitHub repository security posture with retries."""
    headers = {"Accept": "application/vnd.github.v3+json", "User-Agent": "oss-security/2.0"}
    if token:
        headers["Authorization"] = f"token {token}"

    result: dict[str, Any] = {}

    result["has_security_policy"] = api_get(
        f"https://api.github.com/repos/{owner}/{repo}/contents/SECURITY.md", headers
    ) is not None

    workflows = api_get(f"https://api.github.com/repos/{owner}/{repo}/contents/.github/workflows", headers)
    result["has_ci_workflows"] = workflows is not None and isinstance(workflows, list) and len(workflows) > 0

    has_sast = False
    if workflows and isinstance(workflows, list):
        for wf in workflows:
            name = wf.get("name", "").lower()
            path = wf.get("path", "").lower()
            if any(k in name or k in path for k in ("codeql", "sast", "security", "semgrep", "snyk", "trivy")):
                has_sast = True
                break
    result["has_sast"] = has_sast

    # Branch protection
    repo_info = api_get(f"https://api.github.com/repos/{owner}/{repo}", headers)
    default_branch = repo_info.get("default_branch", "main") if isinstance(repo_info, dict) else "main"
    branch_protection = api_get(
        f"https://api.github.com/repos/{owner}/{repo}/branches/{default_branch}/protection", headers
    )
    result["has_branch_protection"] = branch_protection is not None
    result["requires_pr_review"] = False
    if branch_protection and isinstance(branch_protection, dict):
        result["requires_pr_review"] = branch_protection.get("required_pull_request_reviews") is not None

    # Dependabot / Renovate
    result["has_dependabot"] = api_get(
        f"https://api.github.com/repos/{owner}/{repo}/contents/.github/dependabot.yml", headers
    ) is not None
    result["has_renovate"] = api_get(
        f"https://api.github.com/repos/{owner}/{repo}/contents/renovate.json", headers
    ) is not None

    # Signed commits
    commits = api_get(f"https://api.github.com/repos/{owner}/{repo}/commits?per_page=10", headers)
    if commits and isinstance(commits, list):
        signed = sum(1 for c in commits if c.get("commit", {}).get("verification", {}).get("verified", False))
        result["signed_commits_ratio"] = signed / len(commits)
    else:
        result["signed_commits_ratio"] = 0.0

    # Releases
    releases = api_get(f"https://api.github.com/repos/{owner}/{repo}/releases?per_page=1", headers)
    if releases and isinstance(releases, list) and len(releases) > 0:
        latest = releases[0]
        result["latest_release_tag"] = latest.get("tag_name", "N/A")
        result["latest_release_is_prerelease"] = latest.get("prerelease", False)
        assets = latest.get("assets", [])
        binary_exts = (".exe", ".dll", ".so", ".dylib", ".wasm", ".bin", ".a", ".lib")
        result["binary_assets"] = [a["name"] for a in assets if a["name"].lower().endswith(binary_exts)]
    else:
        result["latest_release_tag"] = "N/A"
        result["latest_release_is_prerelease"] = False
        result["binary_assets"] = []

    result["release_signature_note"] = (
        "GitHub API does not expose GPG signature status. "
        "Download release asset and verify manually if critical."
    )

    # Contributor count (approximate)
    contributors = api_get(f"https://api.github.com/repos/{owner}/{repo}/contributors?per_page=100", headers)
    result["contributor_count"] = len(contributors) if contributors and isinstance(contributors, list) else None

    return result


# ── SBOM generators ──────────────────────────────────────────────────────────

def which(cmd: str) -> str | None:
    path = shutil.which(cmd)
    if path:
        return path
    if sys.platform == "win32":
        for ext in (".cmd", ".exe", ".bat"):
            path = shutil.which(cmd + ext)
            if path:
                return path
    return None


def parse_requirements_file(path: str) -> list[dict[str, str]]:
    """Parse a small requirements.txt into top-level package records."""
    packages: list[dict[str, str]] = []
    if not os.path.exists(path):
        return packages

    requirement_pattern = re.compile(
        r"^\s*([A-Za-z0-9_.-]+)(?:\[[^\]]+\])?\s*(?:==|~=|>=|<=|>|<|=)?\s*([^;#\s]+)?"
    )
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()
            if not stripped or stripped.startswith("#") or stripped.startswith("-"):
                continue
            match = requirement_pattern.match(stripped)
            if not match:
                continue
            name = match.group(1)
            version = match.group(2) or ""
            packages.append({"name": name, "version": version})
    return packages


def generate_sbom_pip(project_path: str, use_uv: bool = False) -> dict[str, Any]:
    result: dict[str, Any] = {"manager": "uv" if use_uv else "pip", "packages": [], "transitive_count": 0}
    try:
        requirements = parse_requirements_file(os.path.join(project_path, "requirements.txt"))
        if requirements:
            result["packages"] = requirements
            result["transitive_count"] = len(requirements)
            return result

        if use_uv and which("uv"):
            cmd = ["uv", "pip", "list", "--format=json"]
            proc = subprocess.run(cmd, cwd=project_path, capture_output=True, text=True, timeout=30)
            if proc.returncode == 0:
                packages = json.loads(proc.stdout)
                result["packages"] = [{"name": p["name"], "version": p["version"]} for p in packages]
                result["transitive_count"] = len(packages)
                return result
        # Fallback to pip
        cmd = [sys.executable, "-m", "pip", "list", "--format=json"]
        proc = subprocess.run(cmd, cwd=project_path, capture_output=True, text=True, timeout=30)
        if proc.returncode == 0:
            packages = json.loads(proc.stdout)
            result["packages"] = [{"name": p["name"], "version": p["version"]} for p in packages]
            result["transitive_count"] = len(packages)
    except Exception as e:
        result["error"] = str(e)
    return result


def generate_sbom_npm(project_path: str, pm: str = "npm") -> dict[str, Any]:
    result: dict[str, Any] = {"manager": pm, "packages": [], "transitive_count": 0}
    pm_cmd = which(pm) or pm
    try:
        cmd = [pm_cmd, "ls", "--all", "--json"]
        proc = subprocess.run(cmd, cwd=project_path, capture_output=True, text=True, timeout=60)
        data = json.loads(proc.stdout) if proc.stdout else {}
        deps = data.get("dependencies", {})

        def count_deps(d: dict, depth: int = 0) -> int:
            total = 0
            for name, info in d.items():
                total += 1
                sub = info.get("dependencies", {})
                if sub:
                    total += count_deps(sub, depth + 1)
            return total

        result["transitive_count"] = count_deps(deps)
        result["packages"] = [{"name": name, "version": info.get("version", "unknown")} for name, info in deps.items()]
    except Exception as e:
        result["error"] = str(e)
    return result


def generate_sbom_cargo(project_path: str) -> dict[str, Any]:
    result: dict[str, Any] = {"manager": "cargo", "packages": [], "transitive_count": 0}
    try:
        cmd = ["cargo", "tree", "--prefix", "none", "--format", "{p}"]
        proc = subprocess.run(cmd, cwd=project_path, capture_output=True, text=True, timeout=60)
        if proc.returncode == 0:
            lines = [l.strip() for l in proc.stdout.splitlines() if l.strip()]
            result["transitive_count"] = len(lines)
            cargo_toml = os.path.join(project_path, "Cargo.toml")
            if os.path.exists(cargo_toml):
                try:
                    import tomllib
                    with open(cargo_toml, "rb") as f:
                        cargo = tomllib.load(f)
                    deps = cargo.get("dependencies", {})
                    result["packages"] = [{"name": name} for name in deps.keys()]
                except Exception:
                    pass
    except Exception as e:
        result["error"] = str(e)
    return result


# ── Report printers ──────────────────────────────────────────────────────────

def print_cve_report(vulns: list[dict], package: str, ecosystem: str):
    summary = summarize_vulns(vulns)
    safe_print(f"\n## CVE Report: {package} ({ecosystem})")
    safe_print(f"Total vulnerabilities: {summary['total']}")
    for sev, count in summary["counts"].items():
        if count > 0:
            safe_print(f"  {sev}: {count}")

    if not vulns:
        safe_print("No known vulnerabilities found in OSV database.")
        return

    safe_print()
    for v in summary["cves"]:
        icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡", "LOW": "🟢", "UNKNOWN": "⚪"}.get(v["severity"], "⚪")
        safe_print(f"{icon} **{v['id']}** | Severity: {v['severity']}")
        safe_print(f"   {v['summary']}")
        safe_print()


def print_osv_result(result: dict[str, Any]):
    """Render failures without issuing a vulnerability verdict."""
    package = result["package"]
    if result["version"]:
        package += f"@{result['version']}"
    if result["status"] == "error":
        safe_print(f"\n## CVE Report: {package} ({result['ecosystem']})")
        safe_print(f"UNKNOWN: {result['error']['message']}")
        if result["vulnerabilities"]:
            safe_print("Partial findings from completed pages:")
            print_cve_report(result["vulnerabilities"], package, result["ecosystem"])
        return
    print_cve_report(result["vulnerabilities"], package, result["ecosystem"])


def print_batch_osv_report(report: dict[str, Any], ecosystem: str):
    safe_print(f"\n## Batch OSV Audit ({ecosystem})")
    total_vulns = 0
    has_critical = False
    failures = 0

    results = report["results"]
    for result in results:
        pkg = result["package"]
        if result["version"]:
            pkg += f"@{result['version']}"
        summary = summarize_vulns(result["vulnerabilities"] or [])
        total_vulns += summary["total"]
        if summary["has_critical"] or summary["has_high"]:
            has_critical = True
        if result["status"] == "error":
            failures += 1
            safe_print(f"- {pkg}: UNKNOWN - {result['error']['message']}")
            if summary["total"]:
                safe_print(f"  Partial findings: {summary['total']} known vulns")
            continue
        status = "✅ No known vulnerabilities in OSV" if summary["total"] == 0 else f"⚠️ {summary['total']} vulns"
        safe_print(f"- {pkg}: {status}")

    safe_print(f"\n**Summary**: {len(results) - failures}/{len(results)} package queries completed, {total_vulns} known vulnerabilities in returned records.")
    if failures:
        safe_print(f"INCOMPLETE: {failures} package queries failed; their vulnerability status is unknown.")
    if has_critical:
        safe_print("🚨 **CRITICAL/HIGH severity vulnerabilities detected. Review immediately.**")


def print_github_security_report(owner: str, repo: str, token: str | None = None):
    safe_print(f"\n## GitHub Security Audit: {owner}/{repo}")
    sec = check_github_security(owner, repo, token)

    checks = [
        ("Security Policy (SECURITY.md)", sec.get("has_security_policy")),
        ("CI Workflows", sec.get("has_ci_workflows")),
        ("SAST / CodeQL", sec.get("has_sast")),
        ("Branch Protection", sec.get("has_branch_protection")),
        ("PR Review Required", sec.get("requires_pr_review")),
        ("Dependabot", sec.get("has_dependabot")),
        ("Renovate", sec.get("has_renovate")),
    ]

    for label, val in checks:
        icon = "✅" if val else "❌"
        safe_print(f"{icon} {label}: {'Yes' if val else 'No'}")

    ratio = sec.get("signed_commits_ratio", 0)
    safe_print(f"{'✅' if ratio >= 0.5 else '⚠️' if ratio > 0 else '❌'} Signed Commits (last 10): {ratio:.0%}")

    safe_print(f"\n- **Latest Release**: {sec.get('latest_release_tag', 'N/A')}")
    if sec.get("latest_release_is_prerelease"):
        safe_print("  ⚠️ Latest release is a prerelease")
    if sec.get("binary_assets"):
        safe_print(f"  ⚠️ Binary assets: {', '.join(sec['binary_assets'])}")

    safe_print(f"\n- **Release Signature**: {sec.get('release_signature_note', 'N/A')}")

    contrib = sec.get("contributor_count")
    if contrib is not None:
        safe_print(f"- **Contributors**: {contrib}")
        if contrib <= 1:
            safe_print("  ⚠️ Single contributor  -  bus factor risk")


def print_sbom_report(sbom: dict[str, Any]):
    safe_print(f"\n## SBOM Report ({sbom['manager']})")
    if "error" in sbom:
        safe_print(f"Error: {sbom['error']}")
        return
    safe_print(f"- **Total Dependencies (approx)**: {sbom['transitive_count']}")
    safe_print(f"- **Top-Level Packages**: {len(sbom['packages'])}")
    if sbom["packages"]:
        for pkg in sbom["packages"][:20]:
            ver = pkg.get("version", "")
            safe_print(f"  - {pkg['name']}{' @ ' + ver if ver else ''}")
        if len(sbom["packages"]) > 20:
            safe_print(f"  ... and {len(sbom['packages']) - 20} more")

    if sbom["transitive_count"] > 50:
        safe_print(f"\n⚠️ High transitive dependency count ({sbom['transitive_count']}). Evaluate supply-chain attack surface.")


# ── CLI ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Open-source security audit tool (v2)")
    sub = parser.add_subparsers(dest="command", required=True)

    gh = sub.add_parser("github", help="Audit GitHub repository security posture")
    gh.add_argument("repo", help="Owner/repo, e.g. axios/axios")
    gh.add_argument("--token", help="GitHub personal access token")

    pypi = sub.add_parser("pypi", help="Check PyPI package for CVEs")
    pypi.add_argument("package", help="PyPI package name")
    pypi.add_argument("--version", help="Specific version to check")
    pypi.add_argument("--json", action="store_true", help="Output query status and vulnerability records as JSON")

    npm = sub.add_parser("npm", help="Check npm package for CVEs")
    npm.add_argument("package", help="npm package name")
    npm.add_argument("--version", help="Specific version to check")
    npm.add_argument("--json", action="store_true", help="Output query status and vulnerability records as JSON")

    sbom_cmd = sub.add_parser("sbom", help="Generate minimal SBOM for a project")
    sbom_cmd.add_argument("path", help="Project directory path")
    sbom_cmd.add_argument("--pm", choices=["pip", "npm", "pnpm", "yarn", "cargo", "uv"],
                          required=True, help="Package manager")

    batch = sub.add_parser("batch-osv", help="Batch check multiple packages via OSV")
    batch.add_argument("ecosystem", choices=["PyPI", "pypi", "npm", "cargo", "crates.io", "Go"], help="Package ecosystem")
    batch.add_argument("packages", nargs="+", help="Package names, optionally name@version (supports @scope/name@version)")
    batch.add_argument("--json", action="store_true", help="Output all query results, including failures, as JSON")

    args = parser.parse_args()

    if args.command == "github":
        owner, repo = args.repo.split("/")
        token = resolve_token("github", args.token)
        print_github_security_report(owner, repo, token)
    elif args.command in ("pypi", "npm"):
        ecosystem = "PyPI" if args.command == "pypi" else "npm"
        result = query_osv_single(args.package, ecosystem, args.version)
        if args.json:
            safe_print(json.dumps(result))
        else:
            print_osv_result(result)
        if result["status"] != "ok":
            sys.exit(1)
    elif args.command == "sbom":
        if args.pm in ("pip", "uv"):
            sbom = generate_sbom_pip(args.path, use_uv=(args.pm == "uv"))
        elif args.pm in ("npm", "pnpm", "yarn"):
            sbom = generate_sbom_npm(args.path, pm=args.pm)
        elif args.pm == "cargo":
            sbom = generate_sbom_cargo(args.path)
        else:
            print("Unsupported package manager", file=sys.stderr)
            sys.exit(1)
        print_sbom_report(sbom)
    elif args.command == "batch-osv":
        pkgs = []
        for package in args.packages:
            name, separator, version = package.rpartition("@")
            if separator and name:
                if not version:
                    parser.error("Package version cannot be empty after @")
                pkgs.append((name, version))
            else:
                pkgs.append((package, None))
        ecosystem = {"pypi": "PyPI", "cargo": "crates.io"}.get(args.ecosystem, args.ecosystem)
        results = query_osv_batch(ecosystem, pkgs)
        if args.json:
            safe_print(json.dumps(results))
        else:
            print_batch_osv_report(results, ecosystem)
        if results["status"] != "ok":
            sys.exit(1)


if __name__ == '__main__':
    import oss_cli
    sys.argv.insert(1, 'security')
    oss_cli.main()

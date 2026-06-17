#!/usr/bin/env python3
"""
oss_security.py: 开源项目安全审计脚本。

功能:
    1. 查询 OSV API 检查已知 CVE 漏洞
    2. 生成最小 SBOM (pip/npm/cargo)
    3. 计算传递依赖数量
    4. 检查 GitHub release 签名 (通过 GitHub API)

用法:
    python oss_security.py github <owner>/<repo>
    python oss_security.py pypi <package-name> [--version x.y.z]
    python oss_security.py npm <package-name> [--version x.y.z]
    python oss_security.py sbom <path-to-project> [--pm pip|npm|cargo]

示例:
    python oss_security.py github axios/axios
    python oss_security.py pypi requests --version 2.31.0
    python oss_security.py npm lodash
    python oss_security.py sbom . --pm npm
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone


def api_get(url: str, headers: dict | None = None, timeout: int = 20) -> dict | None:
    req_headers = headers or {}
    req = urllib.request.Request(url, headers=req_headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        print(f"[WARN] HTTP {e.code} for {url}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"[WARN] Error fetching {url}: {e}", file=sys.stderr)
        return None


def check_osv_pypi(package: str, version: str | None = None) -> list[dict]:
    """Query OSV API for PyPI package vulnerabilities."""
    payload = {"package": {"name": package, "ecosystem": "PyPI"}}
    if version:
        payload["version"] = version

    req = urllib.request.Request(
        "https://api.osv.dev/v1/query",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.load(resp)
            return data.get("vulns", [])
    except Exception as e:
        print(f"[WARN] OSV query failed: {e}", file=sys.stderr)
        return []


def check_osv_npm(package: str, version: str | None = None) -> list[dict]:
    """Query OSV API for npm package vulnerabilities."""
    payload = {"package": {"name": package, "ecosystem": "npm"}}
    if version:
        payload["version"] = version

    req = urllib.request.Request(
        "https://api.osv.dev/v1/query",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.load(resp)
            return data.get("vulns", [])
    except Exception as e:
        print(f"[WARN] OSV query failed: {e}", file=sys.stderr)
        return []


def check_github_security(owner: str, repo: str, token: str | None = None) -> dict:
    """Check GitHub security advisories and features."""
    headers = {"Accept": "application/vnd.github.v3+json", "User-Agent": "oss-security/1.0"}
    if token:
        headers["Authorization"] = f"token {token}"

    result = {}

    # Check SECURITY.md
    security_md = api_get(f"https://api.github.com/repos/{owner}/{repo}/contents/SECURITY.md", headers)
    result["has_security_policy"] = security_md is not None

    # Check CodeQL / advanced security (via repo settings, approximate via topics or file presence)
    codeql_workflows = api_get(f"https://api.github.com/repos/{owner}/{repo}/contents/.github/workflows", headers)
    result["has_ci_workflows"] = codeql_workflows is not None and isinstance(codeql_workflows, list) and len(codeql_workflows) > 0

    # Check signed commits on default branch (last 10 commits)
    commits = api_get(f"https://api.github.com/repos/{owner}/{repo}/commits?per_page=10", headers)
    if commits and isinstance(commits, list):
        signed = sum(1 for c in commits if c.get("commit", {}).get("verification", {}).get("verified", False))
        result["signed_commits_ratio"] = f"{signed}/{len(commits)}"
    else:
        result["signed_commits_ratio"] = "N/A"

    # Check latest release signature
    releases = api_get(f"https://api.github.com/repos/{owner}/{repo}/releases?per_page=1", headers)
    if releases and isinstance(releases, list) and len(releases) > 0:
        latest = releases[0]
        result["latest_release_tag"] = latest.get("tag_name", "N/A")
        result["latest_release_is_prerelease"] = latest.get("prerelease", False)
        # GitHub API does not directly expose GPG signature status; note this limitation
        result["release_signature_note"] = "GitHub API does not expose GPG signature status. Download release asset and verify manually if critical."
    else:
        result["latest_release_tag"] = "N/A"
        result["latest_release_is_prerelease"] = False
        result["release_signature_note"] = "No releases found"

    # Check binary artifacts in latest release
    if releases and isinstance(releases, list) and len(releases) > 0:
        assets = releases[0].get("assets", [])
        binary_exts = (".exe", ".dll", ".so", ".dylib", ".wasm", ".bin")
        binary_assets = [a["name"] for a in assets if a["name"].lower().endswith(binary_exts)]
        result["binary_assets_in_release"] = binary_assets or []

    # Dependabot/Renovate config detection
    dependabot = api_get(f"https://api.github.com/repos/{owner}/{repo}/contents/.github/dependabot.yml", headers)
    renovate = api_get(f"https://api.github.com/repos/{owner}/{repo}/contents/renovate.json", headers)
    result["has_dependabot"] = dependabot is not None
    result["has_renovate"] = renovate is not None

    return result


def generate_sbom_pip(project_path: str) -> dict:
    """Generate minimal SBOM for Python project using pip."""
    result = {"manager": "pip", "packages": [], "transitive_count": 0}
    try:
        # Try pip list first
        cmd = [sys.executable, "-m", "pip", "list", "--format=json"]
        proc = subprocess.run(cmd, cwd=project_path, capture_output=True, text=True, timeout=30)
        if proc.returncode == 0:
            packages = json.loads(proc.stdout)
            result["packages"] = [{"name": p["name"], "version": p["version"]} for p in packages]
            result["transitive_count"] = len(packages)
    except Exception as e:
        result["error"] = str(e)
    return result


def generate_sbom_npm(project_path: str) -> dict:
    """Generate minimal SBOM for Node.js project using npm ls."""
    result = {"manager": "npm", "packages": [], "transitive_count": 0}
    npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
    try:
        # npm ls --all --json
        cmd = [npm_cmd, "ls", "--all", "--json"]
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
        # Top-level only for SBOM list
        result["packages"] = [{"name": name, "version": info.get("version", "unknown")} for name, info in deps.items()]
    except Exception as e:
        result["error"] = str(e)
    return result


def generate_sbom_cargo(project_path: str) -> dict:
    """Generate minimal SBOM for Rust project using cargo tree."""
    result = {"manager": "cargo", "packages": [], "transitive_count": 0}
    try:
        cmd = ["cargo", "tree", "--prefix", "none", "--format", "{p}"]
        proc = subprocess.run(cmd, cwd=project_path, capture_output=True, text=True, timeout=60)
        if proc.returncode == 0:
            lines = [l.strip() for l in proc.stdout.splitlines() if l.strip()]
            result["transitive_count"] = len(lines)
            # Parse top-level deps from Cargo.toml if possible
            cargo_toml = os.path.join(project_path, "Cargo.toml")
            if os.path.exists(cargo_toml):
                import tomllib
                with open(cargo_toml, "rb") as f:
                    cargo = tomllib.load(f)
                deps = cargo.get("dependencies", {})
                result["packages"] = [{"name": name} for name in deps.keys()]
    except Exception as e:
        result["error"] = str(e)
    return result


def print_cve_report(vulns: list[dict], package: str, ecosystem: str):
    print(f"\n## CVE Report: {package} ({ecosystem})")
    if not vulns:
        print("No known vulnerabilities found in OSV database.")
        return
    print(f"Found {len(vulns)} known vulnerability(s):\n")
    for v in vulns:
        aliases = v.get("aliases", [])
        cve_id = next((a for a in aliases if a.startswith("CVE-")), v.get("id", "N/A"))
        severity = v.get("database_specific", {}).get("severity", "unknown")
        summary = v.get("summary", "No summary")
        print(f"- **{cve_id}** | Severity: {severity}")
        print(f"  {summary}")
        # Affected versions
        affected = v.get("affected", [])
        if affected:
            ranges = affected[0].get("ranges", [])
            if ranges:
                events = ranges[0].get("events", [])
                versions = [e.get("introduced", e.get("fixed", "")) for e in events]
                print(f"  Affected: {' -> '.join(v for v in versions if v)}")
        print()


def print_github_security_report(owner: str, repo: str, token: str | None = None):
    print(f"\n## GitHub Security Audit: {owner}/{repo}")
    sec = check_github_security(owner, repo, token)
    print(f"- **Security Policy (SECURITY.md)**: {'Yes' if sec['has_security_policy'] else 'No'}")
    print(f"- **CI Workflows**: {'Yes' if sec['has_ci_workflows'] else 'No'}")
    print(f"- **Signed Commits (last 10)**: {sec['signed_commits_ratio']}")
    print(f"- **Latest Release**: {sec['latest_release_tag']} {'(prerelease)' if sec['latest_release_is_prerelease'] else ''}")
    print(f"- **Release Signature**: {sec['release_signature_note']}")
    if sec.get("binary_assets_in_release"):
        print(f"- **Binary Assets in Release**: {', '.join(sec['binary_assets_in_release'])}")
    print(f"- **Dependency Update Tool**: {'Dependabot' if sec['has_dependabot'] else ''} {'Renovate' if sec['has_renovate'] else ''} {'None' if not sec['has_dependabot'] and not sec['has_renovate'] else ''}")


def print_sbom_report(sbom: dict):
    print(f"\n## SBOM Report ({sbom['manager']})")
    if "error" in sbom:
        print(f"Error: {sbom['error']}")
        return
    print(f"- **Total Dependencies (approx)**: {sbom['transitive_count']}")
    print(f"- **Top-Level Packages**: {len(sbom['packages'])}")
    if sbom["packages"]:
        for pkg in sbom["packages"][:20]:
            ver = pkg.get("version", "")
            print(f"  - {pkg['name']}{' @ ' + ver if ver else ''}")
        if len(sbom["packages"]) > 20:
            print(f"  ... and {len(sbom['packages']) - 20} more")


def main():
    parser = argparse.ArgumentParser(description="Open-source security audit tool")
    sub = parser.add_subparsers(dest="command", required=True)

    # github audit
    gh = sub.add_parser("github", help="Audit GitHub repository security posture")
    gh.add_argument("repo", help="Owner/repo, e.g. axios/axios")
    gh.add_argument("--token", help="GitHub personal access token")

    # pypi audit
    pypi = sub.add_parser("pypi", help="Check PyPI package for CVEs")
    pypi.add_argument("package", help="PyPI package name")
    pypi.add_argument("--version", help="Specific version to check")

    # npm audit
    npm = sub.add_parser("npm", help="Check npm package for CVEs")
    npm.add_argument("package", help="npm package name")
    npm.add_argument("--version", help="Specific version to check")

    # sbom
    sbom = sub.add_parser("sbom", help="Generate minimal SBOM for a project")
    sbom.add_argument("path", help="Project directory path")
    sbom.add_argument("--pm", choices=["pip", "npm", "cargo"], required=True, help="Package manager")

    args = parser.parse_args()

    if args.command == "github":
        owner, repo = args.repo.split("/")
        print_github_security_report(owner, repo, args.token)
    elif args.command == "pypi":
        vulns = check_osv_pypi(args.package, args.version)
        print_cve_report(vulns, args.package, "PyPI")
    elif args.command == "npm":
        vulns = check_osv_npm(args.package, args.version)
        print_cve_report(vulns, args.package, "npm")
    elif args.command == "sbom":
        if args.pm == "pip":
            sbom = generate_sbom_pip(args.path)
        elif args.pm == "npm":
            sbom = generate_sbom_npm(args.path)
        elif args.pm == "cargo":
            sbom = generate_sbom_cargo(args.path)
        else:
            print("Unsupported package manager", file=sys.stderr)
            sys.exit(1)
        print_sbom_report(sbom)


if __name__ == "__main__":
    main()

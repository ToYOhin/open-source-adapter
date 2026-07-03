#!/usr/bin/env python3
"""Pure scoring primitives for open-source project evaluation."""

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class ScoreDimension:
    name: str
    weight: int
    score: float = 0.0
    max_score: float = 100.0
    details: list[str] = field(default_factory=list)

    def weighted(self) -> float:
        return (self.score / self.max_score) * self.weight


GRADE_THRESHOLDS = [
    (90, "A"), (80, "B"), (70, "C"), (60, "D"), (50, "E"),
]


def days_since(iso: str | None) -> int | None:
    if not iso:
        return None
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - (dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt)).days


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

    signed_score = int(signed_commits_ratio * 25)
    score += signed_score
    dim.details.append(f"Signed commits: {signed_commits_ratio:.0%} (+{signed_score})")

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

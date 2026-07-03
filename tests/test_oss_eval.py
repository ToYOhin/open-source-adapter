"""
Tests for oss_eval.py scoring logic.

Covers:
- score_governance boundary conditions (max score 100, zero score)
- calc_grade thresholds (A-F)
- score_license permutations
- score_activity commit recency + release frequency combos
- score_community star/fork/contributor tiers
- score_risk deductions
"""

from pathlib import Path

import pytest
from oss_eval import (
    ScoreDimension,
    score_governance,
    calc_grade,
    score_license,
    score_activity,
    score_community,
    score_risk,
    GRADE_THRESHOLDS,
)


REPO_ROOT = Path(__file__).resolve().parents[1]
OSS_EVAL_SOURCE = REPO_ROOT / "scripts" / "oss_eval.py"
OSS_SCORING_SOURCE = REPO_ROOT / "scripts" / "oss_scoring.py"


class TestCalcGrade:
    """Grade boundary tests."""

    @pytest.mark.parametrize("score,expected", [
        (100, "A"), (90, "A"), (89, "B"),
        (80, "B"), (79, "C"), (70, "C"),
        (69, "D"), (60, "D"), (59, "E"),
        (50, "E"), (49, "F"), (0, "F"),
    ])
    def test_grade_boundaries(self, score, expected):
        assert calc_grade(score) == expected

    def test_negative_score_returns_f(self):
        assert calc_grade(-5) == "F"


class TestAdapterOnlyEval:
    """oss_eval should delegate network access to oss_platform adapters."""

    def test_no_legacy_github_api_helper(self):
        source = OSS_EVAL_SOURCE.read_text(encoding="utf-8")
        assert "def github_api(" not in source

    @pytest.mark.parametrize("forbidden", [
        "import socket",
        "import urllib.error",
        "import urllib.request",
        "cache_get",
        "cache_set",
    ])
    def test_no_direct_network_or_cache_imports(self, forbidden):
        source = OSS_EVAL_SOURCE.read_text(encoding="utf-8")
        assert forbidden not in source


class TestScoringModuleSplit:
    """Stage 10 keeps pure scoring logic in oss_scoring."""

    @pytest.mark.parametrize("name", [
        "GRADE_THRESHOLDS",
        "calc_grade",
        "score_license",
        "score_activity",
        "score_community",
        "score_governance",
        "score_risk",
    ])
    def test_scoring_symbols_are_defined_in_oss_scoring(self, name):
        source = OSS_SCORING_SOURCE.read_text(encoding="utf-8")
        if name == "GRADE_THRESHOLDS":
            assert "GRADE_THRESHOLDS =" in source
        else:
            assert f"def {name}(" in source

    @pytest.mark.parametrize("name", [
        "calc_grade",
        "score_license",
        "score_activity",
        "score_community",
        "score_governance",
        "score_risk",
    ])
    def test_oss_eval_reexports_scoring_symbols(self, name):
        source = OSS_EVAL_SOURCE.read_text(encoding="utf-8")
        assert f"def {name}(" not in source
        assert "from oss_scoring import" in source


class TestScoreGovernance:
    """Governance scoring: max 100, min 0."""

    def test_all_checks_passed_and_fully_signed(self):
        """Max score: 65 (checks) + 25 (signed 100%) + 10 (both tools) = 100."""
        dim = score_governance(
            has_security_policy=True,
            has_ci=True,
            has_sast=True,
            has_branch_protection=True,
            requires_pr_review=True,
            has_dep_update_tool=True,
            signed_commits_ratio=1.0,
            has_renovate=True,
            has_dependabot=True,
        )
        assert dim.score == 100
        assert dim.max_score == 100
        assert "Signed commits: 100% (+25)" in dim.details
        assert "Both Dependabot and Renovate configured (+10)" in dim.details

    def test_all_checks_passed_no_signed_commits(self):
        """65 + 0 + 10 = 75."""
        dim = score_governance(
            has_security_policy=True, has_ci=True, has_sast=True,
            has_branch_protection=True, requires_pr_review=True,
            has_dep_update_tool=True, signed_commits_ratio=0.0,
            has_renovate=True, has_dependabot=True,
        )
        assert dim.score == 75

    def test_partial_checks_half_signed(self):
        """3 of 6 checks = 35, signed 50% = 12, one tool = 5 => 52."""
        dim = score_governance(
            has_security_policy=True, has_ci=True, has_sast=False,
            has_branch_protection=False, requires_pr_review=False,
            has_dep_update_tool=True, signed_commits_ratio=0.5,
            has_renovate=False, has_dependabot=True,
        )
        assert dim.score == 35 + 12 + 5  # 52

    def test_zero_everything(self):
        """All false, 0% signed, no tools => 0."""
        dim = score_governance(
            has_security_policy=False, has_ci=False, has_sast=False,
            has_branch_protection=False, requires_pr_review=False,
            has_dep_update_tool=False, signed_commits_ratio=0.0,
            has_renovate=False, has_dependabot=False,
        )
        assert dim.score == 0

    def test_signed_commits_ratio_clamped_at_100(self):
        """Ratio > 1 should still cap at 25 points."""
        dim = score_governance(
            has_security_policy=True, has_ci=True, has_sast=True,
            has_branch_protection=True, requires_pr_review=True,
            has_dep_update_tool=True, signed_commits_ratio=1.5,
            has_renovate=True, has_dependabot=True,
        )
        # min(100, 65 + 37 + 10) -> capped at 100
        assert dim.score == 100

    def test_only_one_dep_tool_no_bonus(self):
        """Has only Dependabot, no Renovate => +10 (dep tool) + 5 (one tool bonus) = 15."""
        dim = score_governance(
            has_security_policy=False, has_ci=False, has_sast=False,
            has_branch_protection=False, requires_pr_review=False,
            has_dep_update_tool=True, signed_commits_ratio=0.0,
            has_renovate=False, has_dependabot=True,
        )
        assert dim.score == 15  # 10 for dep tool + 5 for one tool bonus


class TestScoreLicense:
    """License scoring permutations."""

    @pytest.mark.parametrize("spdx,expected_score,expected_detail", [
        ("MIT", 100, "Permissive"),
        ("Apache-2.0", 100, "Permissive"),
        ("BSD-3-Clause", 100, "Permissive"),
        ("ISC", 100, "Permissive"),
        ("LGPL-3.0", 70, "Weak copyleft"),
        ("MPL-2.0", 70, "Weak copyleft"),
        ("GPL-3.0", 30, "Strong copyleft"),
        ("AGPL-3.0", 30, "Strong copyleft"),
        ("NOASSERTION", 20, "not detected"),
        ("EPL-1.0", 50, "Uncommon"),
    ])
    def test_license_scores(self, spdx, expected_score, expected_detail):
        info = {"license": {"spdx_id": spdx, "name": f"Test-{spdx}"}}
        dim = score_license(info)
        assert dim.score == expected_score
        assert expected_detail in dim.details[1]

    def test_missing_license(self):
        info = {"license": None}
        dim = score_license(info)
        assert dim.score == 20  # NOASSERTion path


class TestScoreActivity:
    """Activity scoring: commit recency + releases + issues + push."""

    def test_very_active_recent_commit_many_releases(self):
        info = {"stargazers_count": 1000, "open_issues_count": 10}
        dim = score_activity(info, latest_commit_days=3, releases_12m=15)
        # commit=40 + release=30 + issue=20 + push=0 (no pushed_at) = 90
        assert dim.score == 90

    def test_stale_repo_no_releases(self):
        info = {"stargazers_count": 50, "open_issues_count": 5}
        dim = score_activity(info, latest_commit_days=400, releases_12m=0)
        # commit=0 + release=0 + issue=15 (ratio=0.1) + push=0 = 15
        assert dim.score == 15

    def test_moderate_activity(self):
        info = {"stargazers_count": 200, "open_issues_count": 20}
        dim = score_activity(info, latest_commit_days=45, releases_12m=4)
        # commit=25 + release=18 + issue=15 (ratio=0.1) + push=0 = 58
        assert dim.score == 58

    def test_no_stars_fallback_issue_score(self):
        info = {"stargazers_count": 0, "open_issues_count": 5}
        dim = score_activity(info, latest_commit_days=7, releases_12m=12)
        # commit=40 + release=30 + issue=10 (fallback) + push=0 = 80
        assert dim.score == 80

    def test_none_commit_days(self):
        info = {"stargazers_count": 100, "open_issues_count": 2}
        dim = score_activity(info, latest_commit_days=None, releases_12m=3)
        # commit=0 + release=18 + issue=20 (ratio=0.02) + push=0 = 38
        assert dim.score == 38


class TestScoreCommunity:
    """Community scoring: popularity + diversity + forks."""

    def test_widely_adopted_diverse(self):
        info = {"stargazers_count": 15000, "forks_count": 2000}
        dim = score_community(info, contributor_count=60)
        # pop=40 + contrib=40 + fork=20 = 100
        assert dim.score == 100

    def test_single_contributor(self):
        info = {"stargazers_count": 5, "forks_count": 0}
        dim = score_community(info, contributor_count=1)
        # pop=3 + contrib=3 + fork=5 = 11
        assert dim.score == 11

    def test_unknown_contributors(self):
        info = {"stargazers_count": 500, "forks_count": 50}
        dim = score_community(info, contributor_count=None)
        # pop=20 (500 stars) + contrib=10 + fork=10 = 40
        assert dim.score == 40

    def test_small_but_known(self):
        info = {"stargazers_count": 150, "forks_count": 20}
        dim = score_community(info, contributor_count=5)
        # pop=20 + contrib=22 + fork=10 = 52
        assert dim.score == 52


class TestScoreRisk:
    """Risk scoring: starts at 100, deductions apply."""

    def test_perfect_repo(self):
        dim = score_risk(
            archived=False, binary_assets=[],
            license_spdx="MIT", latest_commit_days=7,
            detected_deps=["package.json"], size_kb=100,
        )
        assert dim.score == 100

    def test_archived_and_old_and_no_license(self):
        dim = score_risk(
            archived=True, binary_assets=[],
            license_spdx="NOASSERTION", latest_commit_days=800,
            detected_deps=["package.json"], size_kb=100,
        )
        # -40 archived -15 license -20 old = 25
        assert dim.score == 25

    def test_binary_assets_deduction(self):
        dim = score_risk(
            archived=False, binary_assets=["app.exe"],
            license_spdx="MIT", latest_commit_days=30,
            detected_deps=["package.json"], size_kb=100,
        )
        assert dim.score == 85  # -15 binary

    def test_no_deps_for_nontrivial_repo(self):
        dim = score_risk(
            archived=False, binary_assets=[],
            license_spdx="MIT", latest_commit_days=30,
            detected_deps=[], size_kb=100,
        )
        assert dim.score == 90  # -10 no deps

    def test_year_old_not_two_years(self):
        dim = score_risk(
            archived=False, binary_assets=[],
            license_spdx="MIT", latest_commit_days=400,
            detected_deps=["package.json"], size_kb=100,
        )
        assert dim.score == 90  # -10 for >365

    def test_risk_cannot_go_below_zero(self):
        dim = score_risk(
            archived=True, binary_assets=["a.exe", "b.dll"],
            license_spdx="NOASSERTION", latest_commit_days=800,
            detected_deps=[], size_kb=100,
        )
        # -40 -15 -15 -20 -10 = -100, capped at 0
        assert dim.score == 0


class TestScoreDimension:
    """Core dataclass behaviour."""

    def test_weighted_calculation(self):
        dim = ScoreDimension(name="Test", weight=20, score=50, max_score=100)
        assert dim.weighted() == 10.0  # (50/100)*20

    def test_weighted_zero_weight(self):
        dim = ScoreDimension(name="Test", weight=0, score=100)
        assert dim.weighted() == 0.0

    def test_weighted_full_score(self):
        dim = ScoreDimension(name="Test", weight=25, score=100)
        assert dim.weighted() == 25.0

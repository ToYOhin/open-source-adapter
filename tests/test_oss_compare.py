"""Tests for oss_compare.py comparison logic.

Covers:
- rank_results sorting
- generate_recommendations boundaries
- render_comparison_markdown / render_comparison_json output
- render_comparison_csv output
- evaluate_repo mock calls
"""

import csv
import io
import json
import sys
from unittest.mock import patch, MagicMock
import pytest

from oss_eval import EvalResult, ScoreDimension, calc_grade
from oss_compare import (
    rank_results,
    generate_recommendations,
    ComparisonResult,
    render_comparison_markdown,
    render_comparison_json,
    render_comparison_csv,
    evaluate_repo,
)


def _make_result(owner, repo, total_score, dims, concerns=None, grade=None):
    if grade is None:
        grade = calc_grade(total_score)
    return EvalResult(
        owner=owner,
        repo=repo,
        url=f"https://github.com/{owner}/{repo}",
        total_score=total_score,
        max_total=100,
        grade=grade,
        dimensions=dims,
        raw_data={},
        concerns=concerns or [],
        recommendations=[],
    )


def _make_dims(license_score=80, activity_score=70, community_score=60,
               governance_score=50, risk_score=40):
    return [
        ScoreDimension("License", 15, license_score, 100, ["MIT"]),
        ScoreDimension("Activity", 25, activity_score, 100, ["Active"]),
        ScoreDimension("Community", 20, community_score, 100, ["10 stars"]),
        ScoreDimension("Governance", 25, governance_score, 100, ["CI ok"]),
        ScoreDimension("Risk", 15, risk_score, 100, ["Low"]),
    ]


class TestRankResults:
    """Sorting by total_score descending."""

    def test_sort_by_total_score_descending(self):
        r1 = _make_result("a", "a", 90.0, _make_dims())
        r2 = _make_result("b", "b", 70.0, _make_dims())
        r3 = _make_result("c", "c", 80.0, _make_dims())
        ranked = rank_results([r2, r1, r3])
        assert [r.owner for r in ranked] == ["a", "c", "b"]

    def test_tie_breaker_stable_sort(self):
        r1 = _make_result("a", "a", 80.0, _make_dims())
        r2 = _make_result("b", "b", 80.0, _make_dims())
        ranked = rank_results([r1, r2])
        assert [r.owner for r in ranked] == ["a", "b"]

    def test_empty_list(self):
        assert rank_results([]) == []


class TestGenerateRecommendations:
    """Recommendation generation boundaries."""

    def test_empty_results(self):
        assert generate_recommendations([]) == []

    def test_best_overall_picked(self):
        r1 = _make_result("a", "a", 90.0, _make_dims())
        r2 = _make_result("b", "b", 70.0, _make_dims())
        recs = generate_recommendations([r1, r2])
        best = next(r for r in recs if r["type"] == "best_overall")
        assert best["repo"] == "a/a"
        assert best["score"] == 90.0

    def test_best_per_dimension(self):
        dims_a = _make_dims(license_score=100, activity_score=50,
                           community_score=50, governance_score=50, risk_score=50)
        dims_b = _make_dims(license_score=50, activity_score=100,
                           community_score=50, governance_score=50, risk_score=50)
        r1 = _make_result("a", "a", 70.0, dims_a)
        r2 = _make_result("b", "b", 70.0, dims_b)
        recs = generate_recommendations([r1, r2])
        best_license = next(r for r in recs if r["type"] == "best_license")
        best_activity = next(r for r in recs if r["type"] == "best_activity")
        assert best_license["repo"] == "a/a"
        assert best_activity["repo"] == "b/b"

    def test_avoid_flagged_for_archived(self):
        r = _make_result("a", "a", 60.0, _make_dims(), concerns=["Repository is archived"])
        recs = generate_recommendations([r])
        avoid = next(r for r in recs if r["type"] == "avoid")
        assert avoid["repo"] == "a/a"
        assert "archived" in avoid["reason"].lower()

    def test_avoid_flagged_for_gpl(self):
        r = _make_result("a", "a", 60.0, _make_dims(), concerns=["GPL license conflict"])
        recs = generate_recommendations([r])
        avoid = next(r for r in recs if r["type"] == "avoid")
        assert "GPL" in avoid["reason"]

    def test_alternative_when_community_strong(self):
        dims_best = _make_dims(license_score=80, activity_score=80,
                              community_score=50, governance_score=80, risk_score=80)
        dims_comm = _make_dims(license_score=80, activity_score=80,
                              community_score=85, governance_score=80, risk_score=80)
        r_best = _make_result("best", "best", 95.0, dims_best)
        r_comm = _make_result("comm", "comm", 75.0, dims_comm)
        recs = generate_recommendations([r_best, r_comm])
        alt = [r for r in recs if r["type"] == "alternative"]
        assert len(alt) == 1
        assert alt[0]["repo"] == "comm/comm"

    def test_top_n_limits_length(self):
        items = [
            _make_result(f"o{i}", f"r{i}", 50.0 + i, _make_dims())
            for i in range(10)
        ]
        recs = generate_recommendations(items, top_n=2)
        assert len(recs) <= 7

    def test_no_alternative_when_community_weak(self):
        dims = _make_dims(license_score=80, activity_score=80,
                         community_score=70, governance_score=80, risk_score=80)
        r1 = _make_result("a", "a", 95.0, dims)
        r2 = _make_result("b", "b", 85.0, dims)
        recs = generate_recommendations([r1, r2])
        alt = [r for r in recs if r["type"] == "alternative"]
        assert len(alt) == 0


class TestRenderComparisonMarkdown:
    """Markdown output structure."""

    def test_contains_header(self):
        comp = ComparisonResult(
            results=[_make_result("a", "a", 80.0, _make_dims())],
            weights={"License": 15, "Activity": 25},
            recommendations=[],
        )
        md = render_comparison_markdown(comp)
        assert "# OSS Project Comparison" in md

    def test_contains_ranking_table(self):
        comp = ComparisonResult(
            results=[_make_result("a", "a", 80.0, _make_dims())],
            weights={"License": 15},
            recommendations=[],
        )
        md = render_comparison_markdown(comp)
        assert "| Rank |" in md
        assert "a/a" in md

    def test_contains_recommendations(self):
        rec = {"type": "best_overall", "repo": "a/a", "score": 80.0,
               "grade": "A", "reason": "Best overall"}
        comp = ComparisonResult(
            results=[_make_result("a", "a", 80.0, _make_dims())],
            weights={},
            recommendations=[rec],
        )
        md = render_comparison_markdown(comp)
        assert "## Recommendations" in md
        assert "a/a" in md

    def test_contains_decision_matrix(self):
        comp = ComparisonResult(
            results=[_make_result("a", "a", 80.0, _make_dims())],
            weights={"License": 15},
            recommendations=[],
        )
        md = render_comparison_markdown(comp)
        assert "## Decision Matrix" in md
        assert "| Criterion |" in md

    def test_verbose_includes_details(self):
        dims = _make_dims()
        comp = ComparisonResult(
            results=[_make_result("a", "a", 80.0, dims, concerns=["x"])],
            weights={},
            recommendations=[],
        )
        md = render_comparison_markdown(comp, verbose=True)
        assert "## Details: a/a" in md
        assert "**Concerns:**" in md
        assert "- x" in md

    def test_zero_concerns_shows_none(self):
        comp = ComparisonResult(
            results=[_make_result("a", "a", 80.0, _make_dims(), concerns=[])],
            weights={},
            recommendations=[],
        )
        md = render_comparison_markdown(comp)
        assert "None" in md

    def test_multiple_projects_in_table(self):
        comp = ComparisonResult(
            results=[
                _make_result("a", "a", 90.0, _make_dims()),
                _make_result("b", "b", 70.0, _make_dims()),
            ],
            weights={"License": 15},
            recommendations=[],
        )
        md = render_comparison_markdown(comp)
        assert "a/a" in md
        assert "b/b" in md


class TestRenderComparisonJson:
    """JSON output correctness."""

    def test_valid_json(self):
        comp = ComparisonResult(
            results=[_make_result("a", "a", 80.0, _make_dims())],
            weights={"License": 15},
            recommendations=[],
        )
        raw = render_comparison_json(comp)
        data = json.loads(raw)
        assert data["count"] == 1

    def test_weights_preserved(self):
        comp = ComparisonResult(
            results=[],
            weights={"License": 15, "Activity": 25},
            recommendations=[],
        )
        raw = render_comparison_json(comp)
        data = json.loads(raw)
        assert data["weights"] == {"License": 15, "Activity": 25}

    def test_ranking_order(self):
        r1 = _make_result("a", "a", 90.0, _make_dims())
        r2 = _make_result("b", "b", 70.0, _make_dims())
        comp = ComparisonResult(results=[r2, r1], weights={}, recommendations=[])
        raw = render_comparison_json(comp)
        data = json.loads(raw)
        ranking = data["ranking"]
        assert ranking[0]["owner"] == "a"
        assert ranking[1]["owner"] == "b"

    def test_recommendations_included(self):
        rec = {"type": "best_overall", "repo": "a/a", "score": 80.0,
               "grade": "A", "reason": "Best"}
        comp = ComparisonResult(
            results=[_make_result("a", "a", 80.0, _make_dims())],
            weights={},
            recommendations=[rec],
        )
        raw = render_comparison_json(comp)
        data = json.loads(raw)
        assert data["recommendations"] == [rec]

    def test_dimension_weighted_present(self):
        comp = ComparisonResult(
            results=[_make_result("a", "a", 80.0, _make_dims())],
            weights={},
            recommendations=[],
        )
        raw = render_comparison_json(comp)
        data = json.loads(raw)
        dim = data["ranking"][0]["dimensions"][0]
        assert "weighted" in dim
        assert "raw_score" in dim


class TestRenderComparisonCsv:
    """CSV output correctness."""

    def test_csv_header_and_ranking_rows(self):
        comp = ComparisonResult(
            results=[
                _make_result("b", "b", 70.0, _make_dims()),
                _make_result("a", "a", 90.0, _make_dims(), concerns=["check license"]),
            ],
            weights={"License": 15},
            recommendations=[],
        )
        raw = render_comparison_csv(comp)
        rows = list(csv.DictReader(io.StringIO(raw)))

        assert rows[0]["rank"] == "1"
        assert rows[0]["owner"] == "a"
        assert rows[0]["repo"] == "a"
        assert rows[0]["total_score"] == "90.0"
        assert rows[0]["grade"] == "A"
        assert rows[0]["license"] == "80.0"
        assert rows[0]["concern_count"] == "1"
        assert rows[0]["concerns"] == "check license"
        assert rows[1]["owner"] == "b"

    def test_csv_quotes_commas_in_concerns(self):
        comp = ComparisonResult(
            results=[_make_result("a", "a", 80.0, _make_dims(), concerns=["risk, review"])],
            weights={},
            recommendations=[],
        )
        raw = render_comparison_csv(comp)
        rows = list(csv.DictReader(io.StringIO(raw)))
        assert rows[0]["concerns"] == "risk, review"


class TestCompareMainCsv:
    """CLI CSV format routing."""

    def test_main_writes_csv_format(self, tmp_path, monkeypatch):
        output = tmp_path / "compare.csv"
        result = _make_result("a", "a", 90.0, _make_dims(), concerns=["x"])
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "oss_compare.py",
                "https://github.com/a/a",
                "--format",
                "csv",
                "--output",
                str(output),
            ],
        )
        with patch("oss_compare.create_adapter", return_value=MagicMock()), \
             patch("oss_compare.evaluate_repo", return_value=result):
            import oss_compare
            oss_compare.main()

        rows = list(csv.DictReader(io.StringIO(output.read_text(encoding="utf-8"))))
        assert rows[0]["owner"] == "a"
        assert rows[0]["total_score"] == "90.0"


class TestEvaluateRepoMock:
    """evaluate_repo delegates to oss_score.evaluate_with_weights."""

    def test_calls_evaluate_with_weights(self):
        mock_result = _make_result("a", "a", 80.0, _make_dims())
        with patch("oss_score.evaluate_with_weights", return_value=mock_result) as m:
            result = evaluate_repo("a", "a", "https://github.com/a/a", None)
            m.assert_called_once()
            args, kwargs = m.call_args
            assert args[:3] == ("a", "a", "https://github.com/a/a")
            assert result == mock_result

    def test_passes_adapter(self):
        mock_adapter = MagicMock()
        mock_result = _make_result("a", "a", 80.0, _make_dims())
        with patch("oss_score.evaluate_with_weights", return_value=mock_result) as m:
            evaluate_repo("a", "a", "https://github.com/a/a", None, adapter=mock_adapter)
            kwargs = m.call_args[1]
            assert kwargs.get("adapter") is mock_adapter

    def test_passes_cache_and_offline_flags(self):
        mock_result = _make_result("a", "a", 80.0, _make_dims())
        with patch("oss_score.evaluate_with_weights", return_value=mock_result) as m:
            evaluate_repo("a", "a", "https://github.com/a/a", None,
                        use_cache=False, offline=True)
            kwargs = m.call_args[1]
            assert kwargs.get("use_cache") is False
            assert kwargs.get("offline") is True

    def test_passes_default_weights(self):
        mock_result = _make_result("a", "a", 80.0, _make_dims())
        with patch("oss_score.evaluate_with_weights", return_value=mock_result) as m:
            evaluate_repo("a", "a", "https://github.com/a/a", None)
            args = m.call_args[0]
            assert isinstance(args[4], dict)
            assert "License" in args[4]

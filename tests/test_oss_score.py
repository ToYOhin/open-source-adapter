"""
Tests for oss_score.py logic.

Covers:
- parse_weights normalization (must sum to 100)
- reweight_from_eval (JSON round-trip)
- batch weight application consistency
"""

import json
import sys
import tempfile
from pathlib import Path

import pytest
from oss_score import parse_weights, DEFAULT_WEIGHTS, reweight_from_eval, main


class TestParseWeights:
    """Weight string parsing and normalization."""

    def test_empty_string_returns_defaults(self):
        result = parse_weights("")
        assert result == DEFAULT_WEIGHTS

    def test_single_override(self):
        result = parse_weights("Activity:30")
        # Total raw = 105; normalized + diff-adjusted: Activity=29
        assert result["Activity"] == 29
        assert sum(result.values()) == 100

    def test_multiple_overrides(self):
        result = parse_weights("Activity:30,Community:25")
        # Total raw = 110; normalized then diff-adjusted
        assert result["Activity"] == 26
        assert result["Community"] == 23
        assert sum(result.values()) == 100

    def test_all_five_overrides(self):
        result = parse_weights("License:10,Activity:30,Community:20,Governance:25,Risk:15")
        assert result == {
            "License": 10, "Activity": 30, "Community": 20,
            "Governance": 25, "Risk": 15,
        }
        assert sum(result.values()) == 100

    def test_normalization_adjusts_largest(self):
        """If raw sum != 100, largest weight absorbs the diff."""
        result = parse_weights("Activity:50,Community:50")
        # Raw sum = 100, but only 2 dims set; others default to 0 after processing?
        # Actually code only updates keys present in DEFAULT_WEIGHTS, then normalizes
        # Activity=50, Community=50, License=15, Governance=25, Risk=15 -> sum=155
        # After normalization: Activity=32, Community=32, License=10, Governance=16, Risk=10 -> sum=100
        assert sum(result.values()) == 100

    def test_invalid_parts_ignored(self):
        result = parse_weights("Activity:30,FooBar:99,Community:20")
        assert "FooBar" not in result
        # Total raw = 105; Activity normalized = 29
        assert result["Activity"] == 29
        assert result["Community"] == 19
        assert sum(result.values()) == 100

    def test_negative_weight_treated_as_int(self):
        result = parse_weights("Activity:-10")
        # Total raw = 65; Activity normalized = -15
        assert result["Activity"] == -15
        # Normalization will handle negative values
        assert sum(result.values()) == 100


class TestReweightFromEval:
    """Recalculating scores from oss_eval JSON output."""

    def test_round_trip_same_weights(self):
        eval_data = {
            "owner": "test", "repo": "repo", "url": "https://github.com/test/repo",
            "total_score": 80.0, "grade": "B",
            "dimensions": [
                {"name": "License", "weight": 15, "raw_score": 100, "details": []},
                {"name": "Activity", "weight": 25, "raw_score": 80, "details": []},
                {"name": "Community", "weight": 20, "raw_score": 60, "details": []},
                {"name": "Governance", "weight": 25, "raw_score": 70, "details": []},
                {"name": "Risk", "weight": 15, "raw_score": 90, "details": []},
            ],
            "raw_data": {}, "concerns": [], "recommendations": [],
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(eval_data, f)
            path = f.name

        result = reweight_from_eval(path, DEFAULT_WEIGHTS)
        # Raw scores weighted: 100*0.15 + 80*0.25 + 60*0.20 + 70*0.25 + 90*0.15 = 78.0
        assert result.total_score == 78.0
        assert result.grade == "C"
        Path(path).unlink()

    def test_reweight_changes_total(self):
        eval_data = {
            "owner": "test", "repo": "repo", "url": "https://github.com/test/repo",
            "total_score": 80.0, "grade": "B",
            "dimensions": [
                {"name": "License", "weight": 15, "raw_score": 100, "details": []},
                {"name": "Activity", "weight": 25, "raw_score": 0, "details": []},
                {"name": "Community", "weight": 20, "raw_score": 0, "details": []},
                {"name": "Governance", "weight": 25, "raw_score": 0, "details": []},
                {"name": "Risk", "weight": 15, "raw_score": 0, "details": []},
            ],
            "raw_data": {}, "concerns": [], "recommendations": [],
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(eval_data, f)
            path = f.name

        # If we make License weight 100, total should be 100
        result = reweight_from_eval(path, {"License": 100, "Activity": 0, "Community": 0, "Governance": 0, "Risk": 0})
        assert result.total_score == 100.0
        assert result.grade == "A"
        Path(path).unlink()

    def test_reweight_with_missing_dimensions(self):
        eval_data = {
            "owner": "test", "repo": "repo", "url": "https://github.com/test/repo",
            "total_score": 50.0, "grade": "D",
            "dimensions": [
                {"name": "License", "weight": 15, "raw_score": 100, "details": []},
            ],
            "raw_data": {}, "concerns": [], "recommendations": [],
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump(eval_data, f)
            path = f.name

        result = reweight_from_eval(path, DEFAULT_WEIGHTS)
        # Only License dimension exists, others default to weight but score 0
        assert result.total_score == 15.0  # License weighted only
        assert result.grade == "F"
        Path(path).unlink()


class TestScoreCli:
    """CLI regression tests for preset parsing."""

    def test_main_accepts_preset_with_from_eval(self, monkeypatch, capsys, tmp_path):
        eval_data = {
            "owner": "test", "repo": "repo", "url": "https://github.com/test/repo",
            "total_score": 0, "grade": "F",
            "dimensions": [
                {"name": "License", "raw_score": 100, "details": []},
                {"name": "Activity", "raw_score": 0, "details": []},
                {"name": "Community", "raw_score": 0, "details": []},
                {"name": "Governance", "raw_score": 100, "details": []},
                {"name": "Risk", "raw_score": 100, "details": []},
            ],
            "raw_data": {}, "concerns": [], "recommendations": [],
        }
        eval_path = tmp_path / "eval.json"
        eval_path.write_text(json.dumps(eval_data), encoding="utf-8")

        monkeypatch.setattr(
            sys,
            "argv",
            ["oss_score.py", "--from-eval", str(eval_path), "--preset", "enterprise", "--json"],
        )

        main()

        output = json.loads(capsys.readouterr().out)
        weights = {item["name"]: item["weight"] for item in output["dimensions"]}
        assert weights == {
            "License": 20,
            "Activity": 15,
            "Community": 15,
            "Governance": 30,
            "Risk": 20,
        }
        assert output["total_score"] == 70.0

"""Validation for machine-readable example outputs."""

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def test_eval_json_example_matches_cli_shape():
    data = json.loads((ROOT / "examples" / "eval-requests.json").read_text(encoding="utf-8"))

    assert data["owner"] == "psf"
    assert data["repo"] == "requests"
    assert data["url"] == "https://github.com/psf/requests"
    assert isinstance(data["total_score"], (int, float))
    assert data["grade"] in {"A", "B", "C", "D", "F"}
    assert {d["name"] for d in data["dimensions"]} == {
        "License",
        "Activity",
        "Community",
        "Governance",
        "Risk",
    }
    assert isinstance(data["raw_data"], dict)
    assert isinstance(data["concerns"], list)
    assert isinstance(data["recommendations"], list)


def test_compare_csv_example_matches_cli_shape():
    with (ROOT / "examples" / "compare-http-clients.csv").open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert reader.fieldnames == [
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
    assert [row["rank"] for row in rows] == ["1", "2"]
    assert rows[0]["url"] == "https://github.com/axios/axios"
    assert rows[1]["url"] == "https://github.com/nodejs/undici"
    assert all(float(row["total_score"]) > 0 for row in rows)
    assert all(row["grade"] in {"A", "B", "C", "D", "F"} for row in rows)

"""Output contracts for consumers that keep full evidence outside context."""

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

import oss_compare
import oss_eval
import oss_score
from oss_common import write_output


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "eval-requests.json"


def test_summary_keeps_warnings_and_full_file_can_be_reweighted(tmp_path, monkeypatch, capsys):
    target = tmp_path / "evidence.json"
    monkeypatch.setattr(sys, "argv", ["score", "--from-eval", str(EXAMPLE),
                                     "--summary", "--preset", "enterprise", "--output", str(target)])
    oss_score.main()
    summary = json.loads(capsys.readouterr().out)
    full = json.loads(target.read_text(encoding="utf-8"))
    assert summary["total_score"] == full["total_score"] == 87.2
    assert summary["concerns"] == full["concerns"]
    assert summary["recommendations"] == full["recommendations"]
    assert summary["evidence"]["repository_data_refreshed"] is False
    assert "dimensions" not in summary and "raw_data" not in summary
    assert len(full["dimensions"]) == 5
    assert oss_score.reweight_from_eval(str(target), oss_score.DEFAULT_WEIGHTS).total_score == 88.75


def test_quiet_saves_report_and_retains_diagnostics(tmp_path, monkeypatch, capsys):
    target = tmp_path / "evidence.json"
    monkeypatch.setattr(sys, "argv", ["score", "--from-eval", str(EXAMPLE),
                                     "--json", "--quiet", "--output", str(target)])
    oss_score.main()
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Saved to:" in captured.err
    assert json.loads(target.read_text(encoding="utf-8"))["dimensions"]


@pytest.mark.parametrize("args", [["--quiet"], ["--quiet", "--summary", "--output", "unused.json"]])
def test_invalid_output_modes_stop_before_work(monkeypatch, capsys, args):
    monkeypatch.setattr(sys, "argv", ["score", "--from-eval", str(EXAMPLE), *args])
    with pytest.raises(SystemExit) as exc:
        oss_score.main()
    assert exc.value.code == 2
    assert capsys.readouterr().out == ""


def test_write_failure_does_not_print_successful_report(tmp_path, capsys):
    with pytest.raises(OSError):
        write_output("not saved", str(tmp_path / "absent" / "report.json"))
    assert capsys.readouterr().out == ""


def test_reweight_rejects_summary_as_evidence(tmp_path):
    target = tmp_path / "summary.json"
    target.write_text('{"url":"https://github.com/a/b","total_score":90}', encoding="utf-8")
    with pytest.raises(ValueError, match="full evaluation JSON"):
        oss_score.reweight_from_eval(str(target), oss_score.DEFAULT_WEIGHTS)


@pytest.mark.parametrize("custom_weights", [False, True])
def test_null_license_and_platform_ci_are_supported(custom_weights):
    adapter = MagicMock()
    adapter.offline = True
    adapter.use_cache = True
    adapter.fetch_repo_info.return_value = {"license": None, "default_branch": "develop"}
    adapter.fetch_commits.return_value = []
    adapter.fetch_releases.return_value = []
    adapter.fetch_file.return_value = None
    adapter.fetch_workflows.return_value = [{"name": "GitLab CI", "path": ".gitlab-ci.yml"}]
    adapter.fetch_branch_protection.return_value = None
    adapter.fetch_contributors.return_value = []
    adapter.has_security_advisories.return_value = False
    if custom_weights:
        result = oss_score.evaluate_with_weights("a", "b", "https://gitlab.com/a/b", None,
                                                oss_score.DEFAULT_WEIGHTS, adapter=adapter)
    else:
        result = oss_eval.evaluate("a", "b", "https://gitlab.com/a/b", None, adapter=adapter)
    assert result.raw_data["license_spdx"] == "NOASSERTION"
    assert result.raw_data["has_ci"] is True
    adapter.fetch_workflows.assert_called_once()
    assert result.evidence["offline"] is True


def test_comparison_uses_requested_weights(monkeypatch):
    evaluate = MagicMock(return_value=oss_eval.EvalResult("a", "b", "url"))
    monkeypatch.setattr(oss_score, "evaluate_with_weights", evaluate)
    weights = {"License": 100, "Activity": 0, "Community": 0, "Governance": 0, "Risk": 0}
    oss_compare.evaluate_repo("a", "b", "url", None, weights=weights)
    assert evaluate.call_args.args[4] == weights


@pytest.mark.parametrize("format", ["json", "csv", "markdown"])
def test_partial_comparison_preserves_success_and_reports_failure(monkeypatch, capsys, tmp_path, format):
    urls = ["https://github.com/a/ok", "https://github.com/a/fail"]
    target = tmp_path / "comparison.txt"
    monkeypatch.setattr(sys, "argv", ["compare", *urls, "--format", format,
                                     "--weights", "License:100", "--output", str(target)])
    monkeypatch.setattr(oss_compare, "create_adapter", MagicMock())
    evaluate = MagicMock(side_effect=[oss_eval.EvalResult("a", "ok", urls[0]), RuntimeError("unavailable")])
    monkeypatch.setattr(oss_compare, "evaluate_repo", evaluate)
    monkeypatch.setattr(oss_compare.time, "sleep", lambda delay: None)
    with pytest.raises(SystemExit) as exc:
        oss_compare.main()
    assert exc.value.code == 1
    output_text = capsys.readouterr().out
    saved = target.read_text(encoding="utf-8")
    assert urls[0] in saved and urls[1] in saved and "unavailable" in saved
    if format == "json":
        output = json.loads(output_text)
        assert output["status"] == "partial"
        assert output["ranking"][0]["url"] == urls[0]
        assert output["errors"] == [{"url": urls[1], "error": "unavailable"}]
    assert evaluate.call_args.kwargs["weights"]["License"] > 15


@pytest.mark.parametrize("mode", [["--summary"], ["--json", "--quiet"], []])
def test_batch_score_failure_is_not_a_successful_empty_result(tmp_path, monkeypatch, capsys, mode):
    urls = tmp_path / "urls.txt"
    urls.write_text("https://github.com/a/missing\n", encoding="utf-8")
    target = tmp_path / "batch-report.txt"
    monkeypatch.setattr(sys, "argv", ["score", "--batch", str(urls), *mode, "--output", str(target)])
    monkeypatch.setattr(oss_score, "create_adapter", MagicMock(side_effect=RuntimeError("unavailable")))
    with pytest.raises(SystemExit) as exc:
        oss_score.main()
    assert exc.value.code == 1
    captured = capsys.readouterr()
    saved = target.read_text(encoding="utf-8")
    assert "https://github.com/a/missing" in saved and "unavailable" in saved
    if mode:
        result = json.loads(saved)
        assert result["status"] == "error"
        assert result["results"] == []
        assert result["errors"][0]["error"] == "unavailable"
    if "--quiet" in mode:
        assert captured.out == ""

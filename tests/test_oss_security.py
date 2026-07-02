"""Regression tests for oss_security.py CLI and report output."""

import io
import sys

import oss_security


def test_github_command_resolves_token_and_prints_report(monkeypatch):
    seen = {}

    def fake_report(owner, repo, token=None):
        seen.update({"owner": owner, "repo": repo, "token": token})

    monkeypatch.setattr(oss_security, "print_github_security_report", fake_report)
    monkeypatch.setattr(sys, "argv", ["oss_security.py", "github", "axios/axios", "--token", "ghp_cli"])

    oss_security.main()

    assert seen == {"owner": "axios", "repo": "axios", "token": "ghp_cli"}


def test_batch_osv_report_survives_gbk_stdout(monkeypatch):
    buffer = io.BytesIO()
    stream = io.TextIOWrapper(buffer, encoding="gbk", errors="strict")
    monkeypatch.setattr(sys, "stdout", stream)

    oss_security.print_batch_osv_report(
        {
            "requests": [
                {
                    "id": "GHSA-test",
                    "summary": "test vuln",
                    "database_specific": {"severity": "HIGH"},
                }
            ]
        },
        "PyPI",
    )
    stream.flush()

    output = buffer.getvalue().decode("gbk")
    assert "requests" in output
    assert "1 vulns" in output
    assert "CRITICAL/HIGH" in output

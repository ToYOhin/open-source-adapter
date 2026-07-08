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


def test_generate_sbom_pip_reads_project_requirements(tmp_path):
    requirements = tmp_path / "requirements.txt"
    requirements.write_text(
        "\n".join([
            "# top-level dependencies",
            "requests==2.31.0",
            "idna>=3.6",
            "httpx[socks]~=0.28.1 ; python_version >= '3.10'",
            "-r dev-requirements.txt",
        ]),
        encoding="utf-8",
    )

    sbom = oss_security.generate_sbom_pip(str(tmp_path))

    assert sbom["manager"] == "pip"
    assert sbom["transitive_count"] == 3
    assert sbom["packages"] == [
        {"name": "requests", "version": "2.31.0"},
        {"name": "idna", "version": "3.6"},
        {"name": "httpx", "version": "0.28.1"},
    ]

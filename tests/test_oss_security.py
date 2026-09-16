"""Regression tests for oss_security.py CLI and report output."""

import io
import json
import sys
import urllib.error

import pytest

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

    monkeypatch.setattr(oss_security, "api_post", lambda *a, **kw: {"vulns": [{
        "id": "GHSA-test",
        "summary": "test vuln",
        "database_specific": {"severity": "HIGH"},
    }]})
    monkeypatch.setattr(oss_security.time, "sleep", lambda _: None)
    report = oss_security.query_osv_batch("PyPI", [("requests", None)])
    oss_security.print_batch_osv_report(report, "PyPI")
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


@pytest.mark.parametrize("response", [{}, {"vulns": []}])
def test_osv_empty_success_is_explicit_and_keeps_version(monkeypatch, response):
    payloads = []

    def fake_post(url, data, **kwargs):
        payloads.append(json.loads(data))
        return response

    monkeypatch.setattr(oss_security, "api_post", fake_post)
    result = oss_security.query_osv_single("requests", "PyPI", "2.31.0")

    assert result == {
        "status": "ok", "ecosystem": "PyPI", "package": "requests",
        "version": "2.31.0", "vulnerabilities": [], "error": None,
    }
    assert payloads == [{"package": {"name": "requests", "ecosystem": "PyPI"}, "version": "2.31.0"}]


@pytest.mark.parametrize("response,code", [
    (None, "query_failed"),
    ([], "invalid_response"),
    ("not an object", "invalid_response"),
    ({"error": "upstream failed"}, "invalid_response"),
    ({"message": "invalid package"}, "invalid_response"),
    ({"vulns": None}, "invalid_response"),
    ({"vulns": {}}, "invalid_response"),
    ({"vulns": ["bad record"]}, "invalid_response"),
    ({"vulns": [{}]}, "invalid_response"),
    ({"vulns": [{"id": ""}]}, "invalid_response"),
    ({"vulns": [], "error": "failed"}, "invalid_response"),
    ({"vulns": [], "next_page_token": 12}, "invalid_response"),
])
def test_osv_failure_or_malformed_response_has_no_clean_verdict(monkeypatch, capsys, response, code):
    monkeypatch.setattr(oss_security, "api_post", lambda *a, **kw: response)
    result = oss_security.query_osv_single("requests", "PyPI")
    oss_security.print_osv_result(result)

    assert result["status"] == "error"
    assert result["vulnerabilities"] is None
    assert result["error"]["code"] == code
    output = capsys.readouterr().out
    assert "UNKNOWN" in output
    assert "No known" not in output
    assert "Clean" not in output


@pytest.mark.parametrize("json_output", [False, True])
def test_single_cli_failure_exits_nonzero(monkeypatch, capsys, json_output):
    monkeypatch.setattr(oss_security, "api_post", lambda *a, **kw: None)
    argv = ["oss_security.py", "pypi", "requests", "--version", "2.31.0"]
    monkeypatch.setattr(sys, "argv", argv + (["--json"] if json_output else []))

    with pytest.raises(SystemExit) as exc:
        oss_security.main()

    assert exc.value.code == 1
    output = capsys.readouterr().out
    if json_output:
        result = json.loads(output)
        assert result["status"] == "error"
        assert result["package"] == "requests"
        assert result["version"] == "2.31.0"
        assert result["vulnerabilities"] is None
    else:
        assert "UNKNOWN" in output
        assert "requests@2.31.0" in output


def test_npm_json_preserves_vulnerability_record(monkeypatch, capsys):
    vuln = {"id": "GHSA-test", "aliases": ["CVE-2026-0001"], "affected": [{"ranges": []}]}
    monkeypatch.setattr(oss_security, "api_post", lambda *a, **kw: {"vulns": [vuln]})
    monkeypatch.setattr(sys, "argv", ["oss_security.py", "npm", "@scope/pkg", "--version", "1.0.0", "--json"])

    oss_security.main()

    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "ok"
    assert result["ecosystem"] == "npm"
    assert result["package"] == "@scope/pkg"
    assert result["version"] == "1.0.0"
    assert result["vulnerabilities"] == [vuln]


@pytest.mark.parametrize("json_output", [False, True])
def test_batch_cli_partial_preserves_success_failures_and_duplicate_versions(monkeypatch, capsys, json_output):
    responses = iter([{}, None, {"vulns": [{"id": "GHSA-test"}]}])
    payloads = []

    def fake_post(url, data, **kwargs):
        payloads.append(json.loads(data))
        return next(responses)

    monkeypatch.setattr(oss_security, "api_post", fake_post)
    monkeypatch.setattr(oss_security.time, "sleep", lambda _: None)
    argv = ["oss_security.py", "batch-osv", "npm", "@scope/pkg@1.0.0", "@scope/pkg@2.0.0", "@scope/other"]
    monkeypatch.setattr(sys, "argv", argv + (["--json"] if json_output else []))

    with pytest.raises(SystemExit) as exc:
        oss_security.main()

    assert exc.value.code == 1
    assert [p["package"]["name"] for p in payloads] == ["@scope/pkg", "@scope/pkg", "@scope/other"]
    assert [p.get("version") for p in payloads] == ["1.0.0", "2.0.0", None]
    output = capsys.readouterr().out
    if json_output:
        report = json.loads(output)
        assert report["status"] == "partial"
        assert [r["status"] for r in report["results"]] == ["ok", "error", "ok"]
        assert report["results"][0]["vulnerabilities"] == []
        assert report["results"][1]["vulnerabilities"] is None
        assert report["results"][2]["vulnerabilities"] == [{"id": "GHSA-test"}]
    else:
        assert "@scope/pkg@2.0.0: UNKNOWN" in output
        assert "@scope/other: " in output and "1 vulns" in output
        assert "2/3 package queries completed" in output
        assert "INCOMPLETE" in output


@pytest.mark.parametrize("response,status", [({}, "ok"), (None, "error")])
def test_batch_complete_or_all_failed_status(monkeypatch, response, status):
    monkeypatch.setattr(oss_security, "api_post", lambda *a, **kw: response)
    monkeypatch.setattr(oss_security.time, "sleep", lambda _: None)
    report = oss_security.query_osv_batch("PyPI", [("a", None), ("b", None)])
    assert report["status"] == status
    assert len(report["results"]) == 2


def test_osv_unknown_optional_metadata_does_not_crash_report(monkeypatch, capsys):
    vuln = {"id": "GHSA-test", "database_specific": {"severity": None}, "severity": None, "aliases": [None]}
    monkeypatch.setattr(oss_security, "api_post", lambda *a, **kw: {"vulns": [vuln]})
    result = oss_security.query_osv_single("pkg", "npm")
    oss_security.print_osv_result(result)
    assert "Severity: UNKNOWN" in capsys.readouterr().out


@pytest.mark.parametrize("error_kind", ["network", "http", "invalid_json"])
def test_post_failure_retries_without_disclosing_credentials(monkeypatch, capsys, error_kind):
    secret = "ghp_private_request_secret"
    calls = []

    def fake_urlopen(req, timeout):
        calls.append(req)
        if error_kind == "http":
            raise urllib.error.HTTPError(req.full_url, 503, secret, {"Authorization": secret}, None)
        if error_kind == "invalid_json":
            return io.StringIO(secret)
        raise urllib.error.URLError(f"failed with Authorization: {secret}")

    monkeypatch.setattr(oss_security.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(oss_security.time, "sleep", lambda _: None)
    result = oss_security.api_post(f"https://api.osv.dev/v1/query?token={secret}", b"{}", retries=2)

    assert result is None
    assert len(calls) == 2
    output = capsys.readouterr()
    assert secret not in output.out + output.err
    assert "POST failed after 2 attempts" in output.err


def test_post_transient_failure_then_empty_success(monkeypatch):
    calls = []

    def fake_urlopen(req, timeout):
        calls.append(req)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "rate limited", {}, None)
        return io.StringIO("{}")

    monkeypatch.setattr(oss_security.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(oss_security.time, "sleep", lambda _: None)
    result = oss_security.query_osv_single("pkg", "npm")
    assert len(calls) == 2
    assert result["status"] == "ok"
    assert result["vulnerabilities"] == []


def test_osv_pagination_follows_token_only_page_and_keeps_version(monkeypatch):
    responses = iter([
        {"next_page_token": "first"},
        {"vulns": [{"id": "GHSA-a"}], "next_page_token": "second"},
        {"vulns": [{"id": "GHSA-a"}, {"id": "GHSA-b"}]},
    ])
    payloads = []

    def fake_post(url, data, **kwargs):
        payloads.append(json.loads(data))
        return next(responses)

    monkeypatch.setattr(oss_security, "api_post", fake_post)
    result = oss_security.query_osv_single("pkg", "npm", "1.0.0")

    assert result["status"] == "ok"
    assert result["vulnerabilities"] == [{"id": "GHSA-a"}, {"id": "GHSA-b"}]
    assert [p.get("page_token") for p in payloads] == [None, "first", "second"]
    assert all(p["version"] == "1.0.0" for p in payloads)


@pytest.mark.parametrize("second_page,code", [
    (None, "query_failed"),
    ({"vulns": None}, "invalid_response"),
    ({"next_page_token": "first"}, "incomplete_response"),
])
def test_osv_incomplete_pagination_retains_findings_and_never_reports_clean(monkeypatch, capsys, second_page, code):
    responses = iter([
        {"vulns": [{"id": "GHSA-a"}], "next_page_token": "first"}, second_page,
    ])
    monkeypatch.setattr(oss_security, "api_post", lambda *a, **kw: next(responses))
    result = oss_security.query_osv_single("pkg", "npm")
    oss_security.print_osv_result(result)

    assert result["status"] == "error"
    assert result["error"]["code"] == code
    assert result["vulnerabilities"] == [{"id": "GHSA-a"}]
    output = capsys.readouterr().out
    assert "UNKNOWN" in output
    assert "Partial findings" in output
    assert "GHSA-a" in output
    assert "No known" not in output


def test_osv_pagination_has_bounded_request_count(monkeypatch):
    calls = []

    def fake_post(*args, **kwargs):
        calls.append(1)
        return {"next_page_token": str(len(calls))}

    monkeypatch.setattr(oss_security, "api_post", fake_post)
    result = oss_security.query_osv_single("pkg", "npm")
    assert len(calls) == 100
    assert result["status"] == "error"
    assert result["error"]["code"] == "incomplete_response"


@pytest.mark.parametrize("alias,canonical", [("cargo", "crates.io"), ("pypi", "PyPI")])
def test_batch_cli_normalizes_ecosystem_aliases(monkeypatch, capsys, alias, canonical):
    payloads = []

    def fake_post(url, data, **kwargs):
        payloads.append(json.loads(data))
        return {}

    monkeypatch.setattr(oss_security, "api_post", fake_post)
    monkeypatch.setattr(oss_security.time, "sleep", lambda _: None)
    monkeypatch.setattr(sys, "argv", ["oss_security.py", "batch-osv", alias, "pkg@1.0.0", "--json"])

    oss_security.main()

    assert payloads[0]["package"]["ecosystem"] == canonical
    assert json.loads(capsys.readouterr().out)["ecosystem"] == canonical


def test_batch_rejects_empty_version_before_network(monkeypatch):
    def reject_network(*args, **kwargs):
        pytest.fail("Invalid arguments should not query the network")

    monkeypatch.setattr(oss_security, "api_post", reject_network)
    monkeypatch.setattr(sys, "argv", ["oss_security.py", "batch-osv", "npm", "pkg@"])
    with pytest.raises(SystemExit) as exc:
        oss_security.main()
    assert exc.value.code == 2


def test_unified_cli_propagates_incomplete_osv_exit(monkeypatch, capsys):
    import oss_cli

    monkeypatch.setattr(oss_security, "api_post", lambda *a, **kw: None)
    argv = ["oss_cli.py", "security", "npm", "pkg", "--json"]
    monkeypatch.setattr(sys, "argv", argv[:])

    with pytest.raises(SystemExit) as exc:
        oss_cli.main()

    assert exc.value.code == 1
    assert sys.argv == argv
    assert json.loads(capsys.readouterr().out)["status"] == "error"

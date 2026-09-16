"""
Tests for oss_analyze.py pure logic (no GitHub API calls).

Covers:
- extract_readme_info (description, install, usage, badges, guides)
- extract_changelog_entries (version parsing, breaking changes, deprecations, security)
- determine_maintenance_status (active/stale/archived)
- decode_github_content (base64 handling, None handling)
"""

import json
import base64
import sys

import pytest
import oss_analyze
from oss_analyze import (
    extract_readme_info,
    extract_changelog_entries,
    determine_maintenance_status,
    decode_github_content,
    ReadmeInfo,
    ChangelogEntry,
)


class TestDecodeGithubContent:
    def test_valid_base64(self):
        text = "Hello, world!"
        encoded = base64.b64encode(text.encode()).decode()
        item = {"content": encoded}
        assert decode_github_content(item) == text

    def test_none_returns_empty(self):
        assert decode_github_content(None) == ""

    def test_dict_without_content(self):
        assert decode_github_content({"name": "foo"}) == ""

    def test_invalid_base64(self):
        assert decode_github_content({"content": "!!!"}) == ""


class TestExtractReadmeInfo:
    def test_basic_description_and_install(self):
        text = """# MyProject

This is an awesome project for doing things.

## Installation

```bash
npm install myproject
```

## Usage

```js
const mp = require('myproject');
mp.run();
```
"""
        info = extract_readme_info(text)
        assert "awesome project" in info.description
        assert "npm install myproject" in info.install_cmd
        assert "require('myproject')" in info.usage_example

    def test_no_install_section(self):
        text = "# Foo\n\nJust a simple tool.\n"
        info = extract_readme_info(text)
        assert info.description == "Just a simple tool."
        assert info.install_cmd == ""
        assert info.usage_example == ""

    def test_badges_detected(self):
        text = """# Lib
![Build](https://img.shields.io/badge/build-passing)
![Coverage](https://img.shields.io/badge/coverage-90%25)

A library.
"""
        info = extract_readme_info(text)
        assert len(info.badges) == 2
        assert "build-passing" in info.badges[0]

    def test_contributing_and_coc_detected(self):
        text = """# X

Please see CONTRIBUTING.md and our Code of Conduct.
"""
        info = extract_readme_info(text)
        assert info.has_contributing_guide is True
        assert info.has_code_of_conduct is True

    def test_no_contributing_no_coc(self):
        text = "# X\n\nHello.\n"
        info = extract_readme_info(text)
        assert info.has_contributing_guide is False
        assert info.has_code_of_conduct is False

    def test_empty_readme(self):
        info = extract_readme_info("")
        assert info.description == ""
        assert info.badges == []


class TestExtractChangelogEntries:
    def test_standard_markdown_changelog(self):
        text = """# Changelog

## [1.2.0] - 2024-03-15
- Added feature X
- Breaking: removed old API
- Deprecated: legacy mode
- Security: fixed CVE-2024-1234

## [1.1.0] - 2024-02-01
- Bug fix for Y

## 1.0.0 (2024-01-01)
- Initial release
"""
        entries = extract_changelog_entries(text, max_entries=2)
        assert len(entries) == 2
        assert entries[0].version == "1.2.0"
        assert entries[0].date == "2024-03-15"
        assert len(entries[0].breaking_changes) == 1
        assert len(entries[0].deprecations) == 1
        assert len(entries[0].security_fixes) == 1
        assert entries[1].version == "1.1.0"
        assert entries[1].date == "2024-02-01"

    def test_no_changelog_headers(self):
        text = "Just some random text without versions.\n"
        entries = extract_changelog_entries(text)
        assert entries == []

    def test_parenthesized_date_format(self):
        text = "## 2.0.0 (2024-06-01)\n- Major rewrite\n"
        entries = extract_changelog_entries(text)
        assert len(entries) == 1
        assert entries[0].version == "2.0.0"
        assert entries[0].date == "2024-06-01"

    def test_v_prefix(self):
        text = "## v3.1.0\n- Fixed bug\n"
        entries = extract_changelog_entries(text)
        assert entries[0].version == "3.1.0"

    def test_limit_max_entries(self):
        text = "\n".join([f"## {i}.0.0\n- Change {i}\n" for i in range(10)])
        entries = extract_changelog_entries(text, max_entries=3)
        assert len(entries) == 3

    def test_multiple_security_items(self):
        text = """## 1.0.1
- Security: fix XSS
- Security: fix CSRF
- Other change
"""
        entries = extract_changelog_entries(text)
        assert len(entries[0].security_fixes) == 2


class TestDetermineMaintenanceStatus:
    def test_active(self):
        status, action = determine_maintenance_status(7, "2024-06-01", False)
        assert status == "active"
        assert "recent activity" in action
        assert "Safe to adopt" not in action

    def test_slowing(self):
        status, action = determine_maintenance_status(60, "2024-04-01", False)
        assert status == "slowing"
        assert "Monitor" in action

    def test_stale(self):
        status, action = determine_maintenance_status(200, "2023-12-01", False)
        assert status == "stale"
        assert "alternatives" in action.lower()

    def test_unmaintained(self):
        status, action = determine_maintenance_status(400, "2023-01-01", False)
        assert status == "unmaintained"
        assert "Avoid" in action

    def test_archived(self):
        status, action = determine_maintenance_status(7, "2024-06-01", True)
        assert status == "archived"
        assert "archived" in action.lower()

    def test_unknown_commit_days(self):
        status, action = determine_maintenance_status(None, "2024-06-01", False)
        assert status == "unknown"
        assert "Unable" in action


class FakeAnalyzeAdapter:
    def fetch_repo_info(self):
        return {
            "archived": False,
            "pushed_at": "2026-07-01T00:00:00Z",
        }

    def fetch_releases(self, per_page=1):
        return [
            {
                "tag_name": "v1.0.0",
                "published_at": "2026-06-01T00:00:00Z",
            }
        ]

    def fetch_readme(self):
        return "# Demo\n\nA demo project.\n"

    def fetch_changelog(self):
        return "## 1.0.0 - 2026-06-01\n- Initial release\n"


class TestAnalyzeCli:
    def test_main_accepts_offline_arg(self, monkeypatch, capsys):
        monkeypatch.setattr(oss_analyze, "create_adapter", lambda *args, **kwargs: FakeAnalyzeAdapter())
        monkeypatch.setattr(
            sys,
            "argv",
            ["oss_analyze.py", "https://github.com/example/demo", "--offline", "--json"],
        )

        oss_analyze.main()

        payload = json.loads(capsys.readouterr().out)
        assert payload["owner"] == "example"
        assert payload["repo"] == "demo"
        assert payload["latest_version"] == "v1.0.0"

    def test_main_writes_output_file(self, tmp_path, monkeypatch, capsys):
        output = tmp_path / "analysis.json"
        monkeypatch.setattr(oss_analyze, "create_adapter", lambda *args, **kwargs: FakeAnalyzeAdapter())
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "oss_analyze.py",
                "https://github.com/example/demo",
                "--offline",
                "--json",
                "--output",
                str(output),
            ],
        )

        oss_analyze.main()

        payload = json.loads(output.read_text(encoding="utf-8"))
        assert payload["owner"] == "example"
        assert payload["repo"] == "demo"
        assert "Saved to:" in capsys.readouterr().err

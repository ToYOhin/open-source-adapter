"""
Tests for oss_platform.py platform abstraction layer.
"""

import json
from unittest.mock import patch, MagicMock

import pytest
from oss_platform import (
    parse_repo_url,
    create_adapter,
    GitHubAdapter,
    GitLabAdapter,
    PlatformAdapter,
)


class TestParseRepoUrl:
    def test_github_url(self):
        assert parse_repo_url("https://github.com/axios/axios") == ("github", "github.com", "axios", "axios")

    def test_gitlab_com_url(self):
        assert parse_repo_url("https://gitlab.com/gitlab-org/gitlab-runner") == ("gitlab", "gitlab.com", "gitlab-org", "gitlab-runner")

    def test_self_hosted_gitlab_url(self):
        assert parse_repo_url("https://git.example.com/group/project") == ("gitlab", "git.example.com", "group", "project")

    def test_invalid_url_raises(self):
        with pytest.raises(ValueError):
            parse_repo_url("https://example.com")


class TestCreateAdapter:
    def test_github_adapter(self):
        adapter = create_adapter("https://github.com/owner/repo")
        assert isinstance(adapter, GitHubAdapter)
        assert adapter.owner == "owner"
        assert adapter.repo == "repo"

    def test_gitlab_adapter_default_base(self):
        adapter = create_adapter("https://gitlab.com/owner/repo")
        assert isinstance(adapter, GitLabAdapter)
        assert adapter.base_url == "https://gitlab.com"

    def test_gitlab_adapter_custom_base(self):
        adapter = create_adapter("https://gitlab.com/owner/repo", gitlab_url="https://git.example.com")
        assert isinstance(adapter, GitLabAdapter)
        assert adapter.base_url == "https://git.example.com"


class TestGitLabAdapterMock:
    def _mock_response(self, data, status=200):
        mock = MagicMock()
        mock.status = status
        mock.read.return_value = json.dumps(data).encode("utf-8")
        mock.__enter__ = lambda s: s
        mock.__exit__ = lambda *a: None
        return mock

    def test_fetch_repo_info(self):
        adapter = GitLabAdapter("group", "project")
        data = {
            "star_count": 42,
            "forks_count": 3,
            "open_issues_count": 5,
            "archived": False,
            "default_branch": "main",
            "topics": ["ci"],
            "language": "Go",
            "created_at": "2020-01-01T00:00:00Z",
            "last_activity_at": "2024-06-01T00:00:00Z",
            "statistics": {"repository_size": 102400},
            "license": {"key": "MIT", "name": "MIT License"},
        }
        with patch("urllib.request.urlopen", return_value=self._mock_response(data)):
            info = adapter.fetch_repo_info()
        assert info is not None
        assert info["stargazers_count"] == 42
        assert info["license"]["spdx_id"] == "MIT"

    def test_fetch_commits(self):
        adapter = GitLabAdapter("group", "project")
        data = [{"committed_date": "2024-06-01T00:00:00Z"}]
        with patch("urllib.request.urlopen", return_value=self._mock_response(data)):
            commits = adapter.fetch_commits(per_page=1)
        assert commits is not None
        assert commits[0]["commit"]["committer"]["date"] == "2024-06-01T00:00:00Z"

    def test_fetch_releases(self):
        adapter = GitLabAdapter("group", "project")
        data = [{"tag_name": "v1.0", "released_at": "2024-01-01T00:00:00Z", "assets": {"links": [{"name": "bin", "url": "https://example.com/bin"}]}}]
        with patch("urllib.request.urlopen", return_value=self._mock_response(data)):
            releases = adapter.fetch_releases(per_page=1)
        assert releases is not None
        assert releases[0]["tag_name"] == "v1.0"
        assert releases[0]["assets"][0]["name"] == "bin"

    def test_fetch_file(self):
        adapter = GitLabAdapter("group", "project")
        raw = "# README\nHello"
        mock = MagicMock()
        mock.status = 200
        mock.read.return_value = raw.encode("utf-8")
        mock.__enter__ = lambda s: s
        mock.__exit__ = lambda *a: None
        with patch("urllib.request.urlopen", return_value=mock):
            result = adapter.fetch_file("README.md")
        assert result is not None
        import base64
        assert base64.b64decode(result["content"]).decode("utf-8") == raw

    def test_has_security_advisories_false(self):
        adapter = GitLabAdapter("group", "project")
        assert adapter.has_security_advisories() is False

    def test_get_platform_name(self):
        adapter = GitLabAdapter("group", "project")
        assert adapter.get_platform_name() == "gitlab"

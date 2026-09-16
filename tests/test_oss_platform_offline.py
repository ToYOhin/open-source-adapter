"""Platform cache and ref regressions. All responses are local mocks."""

import base64
import io
import json
import urllib.parse
from unittest.mock import Mock

import pytest

import oss_cache
import oss_platform
from oss_platform import GitHubAdapter, GitLabAdapter


def expired_cache(key, data):
    oss_cache._cache_path(key).write_text(json.dumps({
        "cached_at": "2000-01-01T00:00:00+00:00", "key": key, "data": data,
    }), encoding="utf-8")
    assert oss_cache.get(key) is None


@pytest.mark.parametrize("platform", ["github", "gitlab"])
def test_offline_json_reads_expired_cache_without_network(monkeypatch, platform):
    if platform == "github":
        adapter = GitHubAdapter("owner", "repo", offline=True)
        key = "/repos/owner/repo"
        data = {"stargazers_count": 42}
    else:
        adapter = GitLabAdapter("owner", "repo", offline=True)
        key = adapter._cache_key("/projects/owner%2Frepo")
        data = {"star_count": 42}
    expired_cache(key, data)
    network = Mock(side_effect=AssertionError("Offline mode attempted network"))
    monkeypatch.setattr(oss_platform.urllib.request, "urlopen", network)
    oss_platform.reset_api_stats()
    assert adapter.fetch_repo_info()["stargazers_count"] == 42
    network.assert_not_called()
    assert oss_platform.API_STATS == {"requests": 0, "cache_hits": 1, "errors": 0}


@pytest.mark.parametrize("adapter_class", [GitHubAdapter, GitLabAdapter])
@pytest.mark.parametrize("use_cache", [True, False])
def test_offline_cache_misses_never_open_network(monkeypatch, adapter_class, use_cache):
    adapter = adapter_class("owner", "repo", offline=True, use_cache=use_cache)
    network = Mock(side_effect=AssertionError("Offline mode attempted network"))
    monkeypatch.setattr(oss_platform.urllib.request, "urlopen", network)
    assert adapter.fetch_repo_info() is None
    assert adapter.fetch_file("SECURITY.md") is None
    assert adapter.fetch_directory("docs") is None
    assert adapter.fetch_workflows() is None
    assert adapter.fetch_readme() == ""
    assert adapter.fetch_changelog() == ""
    network.assert_not_called()


@pytest.mark.parametrize("raw", ["# Cached README", ""])
def test_gitlab_raw_online_cache_is_reused_offline_when_expired(monkeypatch, raw):
    adapter = GitLabAdapter("group", "repo")
    network = Mock(side_effect=lambda *args, **kwargs: io.BytesIO(raw.encode("utf-8")))
    monkeypatch.setattr(oss_platform.urllib.request, "urlopen", network)
    assert adapter.fetch_readme() == raw
    key = adapter._cache_key("/projects/group%2Frepo/repository/files/README.md/raw?ref=HEAD")
    assert oss_cache.get(key) == raw
    expired_cache(key, raw)
    adapter.offline = True
    assert adapter.fetch_readme() == raw
    network.assert_called_once()


def test_gitlab_raw_cache_respects_no_cache(monkeypatch):
    adapter = GitLabAdapter("group", "repo", use_cache=False)
    network = Mock(side_effect=lambda *args, **kwargs: io.BytesIO(b"README"))
    monkeypatch.setattr(oss_platform.urllib.request, "urlopen", network)
    assert adapter.fetch_readme() == "README"
    assert adapter.fetch_readme() == "README"
    assert network.call_count == 2
    assert oss_cache.stats()["entries"] == 0


def test_gitlab_head_works_for_repository_with_non_main_default(monkeypatch):
    adapter = GitLabAdapter("group", "repo", use_cache=False)
    seen = []

    def response(request, **kwargs):
        url = urllib.parse.urlsplit(request.full_url)
        seen.append(request.full_url)
        if url.path.endswith("/projects/group%2Frepo"):
            return io.BytesIO(json.dumps({"default_branch": "develop"}).encode("utf-8"))
        # GitLab resolves HEAD to the current default branch; a hard-coded main would fail this mock.
        assert urllib.parse.parse_qs(url.query)["ref"] == ["HEAD"]
        if url.path.endswith("/tree"):
            return io.BytesIO(b'[{"name":"guide.md","path":"docs/guide.md","type":"blob"}]')
        return io.BytesIO(b"default branch contents")

    monkeypatch.setattr(oss_platform.urllib.request, "urlopen", response)
    assert adapter.fetch_repo_info()["default_branch"] == "develop"
    assert base64.b64decode(adapter.fetch_file("SECURITY.md")["content"]) == b"default branch contents"
    assert adapter.fetch_directory("docs")[0]["type"] == "file"
    assert adapter.fetch_readme() == "default branch contents"
    assert adapter.fetch_changelog() == "default branch contents"
    assert adapter.fetch_workflows() == [{"name": "GitLab CI", "path": ".gitlab-ci.yml"}]
    assert all("main" not in url for url in seen)


@pytest.mark.parametrize("adapter_class", [GitHubAdapter, GitLabAdapter])
@pytest.mark.parametrize("method", ["fetch_file", "fetch_directory"])
def test_explicit_ref_and_path_are_encoded(monkeypatch, adapter_class, method):
    adapter = adapter_class("owner", "repo", use_cache=False)
    seen = []

    def response(request, **kwargs):
        seen.append(request.full_url)
        if "/raw?" in request.full_url:
            return io.BytesIO(b"file contents")
        return io.BytesIO(b"[]" if method == "fetch_directory" else b"{}")

    monkeypatch.setattr(oss_platform.urllib.request, "urlopen", response)
    branch = "feature/review & fix#1"
    path = "docs/design #1.md"
    getattr(adapter, method)(path, ref=branch)
    url = urllib.parse.urlsplit(seen[0])
    assert urllib.parse.parse_qs(url.query)["ref"] == [branch]
    assert "feature%2Freview" in seen[0]
    assert "%26" in seen[0]
    assert "%23" in seen[0]
    assert url.fragment == ""
    if adapter_class is GitLabAdapter and method == "fetch_directory":
        assert urllib.parse.parse_qs(url.query)["path"] == [path]
    else:
        assert path in urllib.parse.unquote(url.path)


def test_github_branch_protection_encodes_branch(monkeypatch):
    adapter = GitHubAdapter("owner", "repo")
    api = Mock(return_value={})
    monkeypatch.setattr(adapter, "_api_get", api)
    adapter.fetch_branch_protection("release/v1#stable")
    api.assert_called_once_with("/repos/owner/repo/branches/release%2Fv1%23stable/protection")


def test_gitlab_issue_templates_directory_is_not_ci(monkeypatch):
    adapter = GitLabAdapter("owner", "repo")
    raw = Mock(return_value=None)
    api = Mock(return_value=[{"name": "issue_templates", "type": "tree"}])
    monkeypatch.setattr(adapter, "_fetch_raw", raw)
    monkeypatch.setattr(adapter, "_api_get", api)
    assert adapter.fetch_workflows() is None
    raw.assert_called_once_with("/projects/owner%2Frepo/repository/files/.gitlab-ci.yml/raw?ref=HEAD")
    api.assert_not_called()

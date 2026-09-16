"""Adapter generation checks focus on valid output and preserving existing files."""

import sys

import pytest

import oss_integrate as integrate


@pytest.mark.parametrize("language", ["ts", "js", "py", "go", "rs"])
def test_each_language_renders(language):
    files = integrate.generate_adapter(language, "http", "http-client")
    assert set(files) == {f"http_client.{language}", f"http_client_test.{language}"}
    assert all("HttpClient" in text for text in files.values())


def test_go_has_one_package_declaration_and_no_unused_fmt():
    files = integrate.generate_adapter("go", "adapters", "http-client")
    source = files["http_client.go"]
    assert source.count("package adapters") == 1
    assert source.count('"context"') == 1
    assert '"fmt"' not in source


@pytest.mark.parametrize("adapter_name", [
    "../escaped", r"..\escaped", "/absolute", r"C:\absolute", "a/b", "a\\b", "a.b", "", "con", "LPT1",
])
def test_invalid_adapter_name_is_rejected(adapter_name):
    with pytest.raises(ValueError, match="adapter-name"):
        integrate.generate_adapter("py", "requests", adapter_name)


def invoke(monkeypatch, project, *options):
    monkeypatch.setattr(sys, "argv", [
        "oss_integrate.py", "--project", str(project), "--language", "go",
        "--package", "adapters", "--adapter-name", "http-client", *options,
    ])
    integrate.main()


def test_existing_second_file_refuses_before_writing_first(monkeypatch, tmp_path, capsys):
    output = tmp_path / "src" / "adapters"
    output.mkdir(parents=True)
    existing = output / "http_client_test.go"
    existing.write_text("user content", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        invoke(monkeypatch, tmp_path)
    assert exc.value.code == 2
    assert existing.read_text(encoding="utf-8") == "user content"
    assert not (output / "http_client.go").exists()
    assert "--force" in capsys.readouterr().err


def test_force_replaces_expected_files_only(monkeypatch, tmp_path):
    output = tmp_path / "src" / "adapters"
    output.mkdir(parents=True)
    existing = output / "http_client.go"
    existing.write_text("old generated content", encoding="utf-8")
    other = output / "other.go"
    other.write_text("user content", encoding="utf-8")
    invoke(monkeypatch, tmp_path, "--force")
    assert "type HttpClientImpl" in existing.read_text(encoding="utf-8")
    assert other.read_text(encoding="utf-8") == "user content"


@pytest.mark.parametrize("out_dir", ["../outside", "src/../../../outside"])
def test_output_cannot_escape_project(monkeypatch, tmp_path, out_dir):
    with pytest.raises(SystemExit) as exc:
        invoke(monkeypatch, tmp_path, "--out-dir", out_dir)
    assert exc.value.code == 2
    assert not (tmp_path.parent / "outside").exists()
    assert not (tmp_path / "src").exists()


def test_absolute_output_is_rejected(monkeypatch, tmp_path):
    with pytest.raises(SystemExit) as exc:
        invoke(monkeypatch, tmp_path, "--out-dir", str(tmp_path / "absolute"))
    assert exc.value.code == 2
    assert not (tmp_path / "absolute").exists()


def test_force_never_follows_output_file_symlink(monkeypatch, tmp_path):
    output = tmp_path / "src" / "adapters"
    output.mkdir(parents=True)
    target = tmp_path / "original.go"
    target.write_text("user content", encoding="utf-8")
    link = output / "http_client.go"
    try:
        link.symlink_to(target)
    except OSError as exc:
        pytest.skip(f"File symlink creation unavailable: {exc}")
    with pytest.raises(SystemExit) as exc:
        invoke(monkeypatch, tmp_path, "--force")
    assert exc.value.code == 2
    assert target.read_text(encoding="utf-8") == "user content"
    assert not (output / "http_client_test.go").exists()


@pytest.mark.parametrize("package", ["example.com/client", "go", "_", "type"])
def test_go_rejects_invalid_package_identifier(package):
    with pytest.raises(ValueError, match="local package identifier"):
        integrate.generate_adapter("go", package, "http-client")

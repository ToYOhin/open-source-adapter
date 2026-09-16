"""Quickstart isolation regressions; subprocesses are mocked, no packages installed."""

import subprocess
import sys
from unittest.mock import Mock

import pytest

import oss_quickstart as quickstart


@pytest.fixture
def isolated_run(tmp_path, monkeypatch):
    workdir = tmp_path / "quickstart"
    workdir.mkdir()
    monkeypatch.setattr(quickstart.tempfile, "mkdtemp", lambda **_: str(workdir))
    monkeypatch.setattr(quickstart, "which", lambda cmd: cmd)
    python_path = workdir / ".venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    calls = []

    def fake_subprocess(cmd, **kwargs):
        calls.append(list(cmd))
        if "venv" in cmd:
            python_path.parent.mkdir(parents=True, exist_ok=True)
            python_path.touch()
        return subprocess.CompletedProcess(cmd, 0, stdout="mock output", stderr="")

    monkeypatch.setattr(quickstart.subprocess, "run", fake_subprocess)

    def invoke(*options):
        monkeypatch.setattr(sys, "argv", ["oss_quickstart.py", "pip", "example-package", *options])
        quickstart.main()

    return invoke, calls, python_path, workdir


@pytest.mark.parametrize("failure", [
    subprocess.CalledProcessError(1, ["python", "-m", "venv"], stderr="venv unavailable"),
    subprocess.TimeoutExpired(["python", "-m", "venv"], 60),
    FileNotFoundError("Python missing"),
])
def test_venv_creation_failure_never_installs(isolated_run, monkeypatch, capsys, failure):
    invoke, _, _, workdir = isolated_run
    runner = Mock(side_effect=failure)
    monkeypatch.setattr(quickstart.subprocess, "run", runner)
    with pytest.raises(SystemExit) as exc:
        invoke()
    assert exc.value.code == 1
    assert runner.call_count == 1
    assert "install" not in runner.call_args.args[0]
    assert workdir.exists()
    output = capsys.readouterr()
    assert "Failed:" in output.err
    assert "retained for inspection" in output.out


def test_missing_venv_interpreter_never_installs(isolated_run, monkeypatch, capsys):
    invoke, _, _, _ = isolated_run
    runner = Mock(return_value=subprocess.CompletedProcess([], 0, "", ""))
    monkeypatch.setattr(quickstart.subprocess, "run", runner)
    with pytest.raises(SystemExit) as exc:
        invoke()
    assert exc.value.code == 1
    assert runner.call_count == 1
    assert "did not produce a Python interpreter" in capsys.readouterr().err


@pytest.mark.parametrize("failure", [
    subprocess.CalledProcessError(1, ["python", "-m", "pip", "--version"], stderr="No module named pip"),
    subprocess.TimeoutExpired(["python", "-m", "pip", "--version"], 60),
])
def test_venv_pip_probe_failure_never_installs(isolated_run, monkeypatch, failure):
    invoke, calls, python_path, _ = isolated_run
    normal_run = quickstart.subprocess.run

    def failing_pip(cmd, **kwargs):
        if "--version" in cmd:
            calls.append(list(cmd))
            raise failure
        return normal_run(cmd, **kwargs)

    monkeypatch.setattr(quickstart.subprocess, "run", failing_pip)
    with pytest.raises(SystemExit) as exc:
        invoke()
    assert exc.value.code == 1
    assert calls[-1] == [str(python_path), "-m", "pip", "--version"]
    assert not any("install" in cmd for cmd in calls)


def test_install_and_smoke_use_only_venv_python(isolated_run):
    invoke, calls, python_path, _ = isolated_run
    invoke("--import-test", "import example")
    assert calls[-2] == [str(python_path), "-m", "pip", "install", "example-package"]
    assert calls[-1] == [str(python_path), "-c", "import example"]


def test_explicit_no_venv_is_warned_and_config_does_not_leak(isolated_run, capsys):
    invoke, calls, _, _ = isolated_run
    invoke()
    calls.clear()
    invoke("--no-venv", "--import-test", "import example")
    assert calls == [
        [sys.executable, "-m", "pip", "install", "example-package"],
        [sys.executable, "-c", "import example"],
    ]
    assert "changes persist outside the temporary directory" in capsys.readouterr().err


def test_install_failure_reports_failure_not_success(isolated_run, monkeypatch, capsys):
    invoke, _, _, _ = isolated_run
    runner = Mock(return_value=subprocess.CompletedProcess([], 1, "", "install failed"))
    monkeypatch.setattr(quickstart.subprocess, "run", runner)
    with pytest.raises(SystemExit) as exc:
        invoke("--no-venv", "--import-test", "import example")
    assert exc.value.code == 1
    assert runner.call_count == 1
    assert "Success" not in capsys.readouterr().out


def test_run_does_not_mutate_shared_command(monkeypatch, tmp_path):
    monkeypatch.setattr(quickstart, "which", lambda _: "resolved-executable")
    runner = Mock(return_value=subprocess.CompletedProcess([], 0, "", ""))
    monkeypatch.setattr(quickstart.subprocess, "run", runner)
    command = ["npm", "init", "-y"]
    quickstart.run(command, str(tmp_path))
    assert command == ["npm", "init", "-y"]
    assert runner.call_args.args[0][0] == "resolved-executable"

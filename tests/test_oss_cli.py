"""Tests for oss_cli.py unified CLI dispatcher.

Covers:
- No args / --help prints help and exits 0
- Unknown command prints help and exits 1
- Each subcommand dispatches to the correct module
- sys.argv is restored after dispatch (including on exception)
"""

import sys
from unittest.mock import patch
import pytest

import oss_cli


class TestHelp:
    """Help output and exit code tests."""

    def test_no_args_prints_help_and_exits_0(self, capsys):
        with patch.object(sys, "argv", ["oss_cli.py"]):
            with pytest.raises(SystemExit) as exc_info:
                oss_cli.main()
        assert exc_info.value.code == 0
        captured = capsys.readouterr()
        assert "Unified OSS adapter CLI" in captured.out

    def test_help_flag_prints_help_and_exits_0(self, capsys):
        for flag in ("-h", "--help", "help"):
            with patch.object(sys, "argv", ["oss_cli.py", flag]):
                with pytest.raises(SystemExit) as exc_info:
                    oss_cli.main()
            assert exc_info.value.code == 0
            captured = capsys.readouterr()
            assert "Unified OSS adapter CLI" in captured.out

    def test_unknown_command_prints_help_and_exits_1(self, capsys):
        with patch.object(sys, "argv", ["oss_cli.py", "unknown"]):
            with pytest.raises(SystemExit) as exc_info:
                oss_cli.main()
        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "Unknown command: unknown" in captured.err
        assert "Unified OSS adapter CLI" in captured.err


class TestDispatch:
    """Subcommand dispatch tests."""

    @pytest.mark.parametrize("cmd, module_name", [
        ("eval", "oss_eval"),
        ("score", "oss_score"),
        ("compare", "oss_compare"),
        ("analyze", "oss_analyze"),
        ("security", "oss_security"),
        ("integrate", "oss_integrate"),
        ("quickstart", "oss_quickstart"),
    ])
    def test_subcommand_dispatches_to_correct_module(self, cmd, module_name):
        with patch(f"{module_name}.main") as mock_main:
            with patch.object(sys, "argv", ["oss_cli.py", cmd, "--flag"]):
                oss_cli.main()
        mock_main.assert_called_once()


class TestArgvRestoration:
    """sys.argv restoration tests."""

    def test_argv_restored_after_successful_dispatch(self):
        original_argv = ["oss_cli.py", "eval", "https://github.com/axios/axios"]
        with patch("oss_eval.main"):
            with patch.object(sys, "argv", original_argv.copy()):
                oss_cli.main()
                assert sys.argv == original_argv

    def test_argv_restored_when_main_raises(self):
        original_argv = ["oss_cli.py", "eval", "https://github.com/axios/axios"]
        with patch("oss_eval.main", side_effect=RuntimeError("boom")):
            with patch.object(sys, "argv", original_argv.copy()):
                with pytest.raises(RuntimeError, match="boom"):
                    oss_cli.main()
                assert sys.argv == original_argv

    def test_argv_stripped_before_module_main(self):
        """Module main should see argv without the subcommand."""
        seen = {}

        def capture_main():
            seen["argv"] = sys.argv[:]

        with patch("oss_eval.main", side_effect=capture_main):
            with patch.object(
                sys,
                "argv",
                ["oss_cli.py", "eval", "https://github.com/axios/axios", "--json"],
            ):
                oss_cli.main()
        assert seen["argv"] == [
            "oss_cli.py",
            "https://github.com/axios/axios",
            "--json",
        ]
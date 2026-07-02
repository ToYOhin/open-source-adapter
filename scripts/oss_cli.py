#!/usr/bin/env python3
"""oss_cli.py: Unified CLI entry point for all OSS adapter tools.

Subcommands:
    eval        Evaluate an open-source project (v2, GitHub + GitLab)
    score       Customizable OSS scoring engine
    compare     Compare multiple open-source projects
    analyze     Analyze a project's README and CHANGELOG
    security    Open-source security audit (github, pypi, npm, sbom, batch-osv)
    integrate   Generate adapter layer template
    quickstart  Quick-start install and smoke-test a package

Usage:
    python oss_cli.py eval https://github.com/axios/axios --json
    python oss_cli.py compare --from-file urls.txt --recommend
    python oss_cli.py security github axios/axios --token ghp_xxx
    python oss_cli.py quickstart npm lodash --import-test "console.log(1)"
"""

import sys

import oss_eval
import oss_score
import oss_compare
import oss_analyze
import oss_security
import oss_integrate
import oss_quickstart

_COMMANDS = {
    "eval": oss_eval,
    "score": oss_score,
    "compare": oss_compare,
    "analyze": oss_analyze,
    "security": oss_security,
    "integrate": oss_integrate,
    "quickstart": oss_quickstart,
}

_HELP = """Unified OSS adapter CLI

Usage: python oss_cli.py <command> [args...]

Commands:
  eval        Evaluate an open-source project (oss_eval.py)
  score       Customizable scoring engine (oss_score.py)
  compare     Compare multiple projects (oss_compare.py)
  analyze     README/CHANGELOG analysis (oss_analyze.py)
  security    Security audit (oss_security.py)
              Subcommands: github, pypi, npm, sbom, batch-osv
  integrate   Generate adapter template (oss_integrate.py)
  quickstart  Install & smoke-test a package (oss_quickstart.py)

Examples:
  python oss_cli.py eval https://github.com/axios/axios --json
  python oss_cli.py score https://github.com/axios/axios --weights "Activity:30"
  python oss_cli.py compare --from-file urls.txt --recommend
  python oss_cli.py analyze https://github.com/axios/axios --json
  python oss_cli.py security github axios/axios
  python oss_cli.py integrate --project . --language ts --package axios --adapter-name http-client
  python oss_cli.py quickstart npm lodash --import-test "console.log(1)"
"""


def main() -> None:
    """Dispatch to the appropriate module based on the first positional arg."""
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print(_HELP)
        sys.exit(0)

    cmd = sys.argv[1]
    if cmd not in _COMMANDS:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        print(_HELP, file=sys.stderr)
        sys.exit(1)

    # Strip the subcommand from argv and delegate to the module's main()
    old_argv = sys.argv[:]
    sys.argv = [old_argv[0]] + old_argv[2:]
    try:
        _COMMANDS[cmd].main()
    finally:
        sys.argv = old_argv


if __name__ == "__main__":
    main()

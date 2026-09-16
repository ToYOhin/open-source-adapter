#!/usr/bin/env python3
"""
oss_quickstart.py: 在临时目录快速安装并验证一个包。

支持: npm, pnpm, yarn, pip, uv, cargo

用法:
    python oss_quickstart.py npm <package-name> [--import-test "..."] [--timeout 60]
    python oss_quickstart.py pnpm <package-name> [--import-test "..."]
    python oss_quickstart.py yarn <package-name> [--import-test "..."]
    python oss_quickstart.py pip <package-name> [--import-test "..."] [--no-venv] [--timeout 60]
    python oss_quickstart.py uv <package-name> [--import-test "..."] [--timeout 60]
    python oss_quickstart.py cargo <crate-name> [--timeout 60]

示例:
    python oss_quickstart.py npm lodash --import-test "const _ = require('lodash'); console.log(_.VERSION)"
    python oss_quickstart.py uv requests --import-test "import requests; print(requests.__version__)"
    python oss_quickstart.py pip numpy --import-test "import numpy; print(numpy.__version__)" --no-venv
"""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time


def which(cmd: str) -> str | None:
    """Cross-platform which with .cmd/.exe support on Windows."""
    path = shutil.which(cmd)
    if path:
        return path
    if sys.platform == "win32":
        for ext in (".cmd", ".exe", ".bat"):
            path = shutil.which(cmd + ext)
            if path:
                return path
    return None


def run(cmd: list[str] | None, cwd: str, check: bool = True, timeout: int = 60):
    if cmd is None:
        return None
    cmd = list(cmd)
    # Resolve executable path for Windows
    exe = which(cmd[0])
    if exe:
        cmd[0] = exe
    print(f"[RUN] {' '.join(cmd)}")
    try:
        return subprocess.run(cmd, cwd=cwd, check=check, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        print(f"[TIMEOUT] Command timed out after {timeout}s: {' '.join(cmd)}", file=sys.stderr)
        raise


PM_CONFIG = {
    "npm": {
        "init": ["npm", "init", "-y"],
        "install": lambda pkg: ["npm", "install", pkg],
        "run": lambda cmd: ["node", "-e", cmd],
        "exe": "npm",
    },
    "pnpm": {
        "init": ["pnpm", "init"],
        "install": lambda pkg: ["pnpm", "add", pkg],
        "run": lambda cmd: ["node", "-e", cmd],
        "exe": "pnpm",
    },
    "yarn": {
        "init": ["yarn", "init", "-y"],
        "install": lambda pkg: ["yarn", "add", pkg],
        "run": lambda cmd: ["node", "-e", cmd],
        "exe": "yarn",
    },
    "pip": {
        "init": None,  # venv optional
        "install": lambda pkg: [sys.executable, "-m", "pip", "install", pkg],
        "run": lambda cmd: [sys.executable, "-c", cmd],
        "exe": sys.executable,
    },
    "uv": {
        "init": ["uv", "venv"],
        "install": lambda pkg: ["uv", "pip", "install", pkg],
        "run": lambda cmd: ["uv", "run", "python", "-c", cmd],
        "exe": "uv",
    },
    "cargo": {
        "init": ["cargo", "init", "--name", "oss_test"],
        "install": lambda pkg: ["cargo", "add", pkg],
        "run": lambda cmd: None,
        "exe": "cargo",
    },
}


def main():
    parser = argparse.ArgumentParser(description="Quick-start install and smoke-test a package")
    parser.add_argument("pm", choices=list(PM_CONFIG.keys()), help="Package manager")
    parser.add_argument("package", help="Package name")
    parser.add_argument("--import-test", help="One-liner to run after install for smoke test")
    parser.add_argument("--no-venv", action="store_true", help="Install into the current Python environment (pip only; changes persist)")
    parser.add_argument("--timeout", type=int, default=60, help="Timeout per command in seconds (default: 60)")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be greater than zero")
    if args.no_venv and args.pm != "pip":
        parser.error("--no-venv is supported only with pip")

    # Per-run commands must not leak a previous temporary environment into a later run.
    cfg = PM_CONFIG[args.pm].copy()
    exe_name = cfg["exe"]
    exe_path = which(exe_name)
    if exe_path is None:
        print(f"Error: '{exe_name}' not found in PATH. Please install it first.", file=sys.stderr)
        sys.exit(1)

    tmpdir = tempfile.mkdtemp(prefix=f"oss-{args.pm}-")
    print(f"Working dir: {tmpdir}")
    start_time = time.time()

    try:
        # Init step
        if args.pm == "pip":
            if not args.no_venv:
                run([sys.executable, "-m", "venv", ".venv"], tmpdir, timeout=args.timeout)
                python_path = os.path.join(tmpdir, ".venv", "Scripts", "python.exe") if sys.platform == "win32" else os.path.join(tmpdir, ".venv", "bin", "python")
                if not os.path.isfile(python_path):
                    raise RuntimeError("venv creation did not produce a Python interpreter; installation stopped")
                # Check pip through the isolated interpreter. Never fall back to the host.
                run([python_path, "-m", "pip", "--version"], tmpdir, timeout=args.timeout)
                cfg["install"] = lambda pkg: [python_path, "-m", "pip", "install", pkg]
                cfg["run"] = lambda cmd: [python_path, "-c", cmd]
            else:
                print(
                    f"[WARN] --no-venv: installing into the current Python environment ({sys.executable}); "
                    "changes persist outside the temporary directory.",
                    file=sys.stderr,
                )
        elif args.pm == "uv":
            run(cfg["init"], tmpdir, timeout=args.timeout)
        elif args.pm == "cargo":
            run(cfg["init"], tmpdir, timeout=args.timeout)
        else:
            run(cfg["init"], tmpdir, timeout=args.timeout)

        # Install
        result = run(cfg["install"](args.package), tmpdir, check=False, timeout=args.timeout)
        if result and result.returncode != 0:
            print(f"Install failed:\n{result.stderr}", file=sys.stderr)
            sys.exit(1)
        print("Install OK")

        # Smoke test
        if args.import_test:
            result = run(cfg["run"](args.import_test), tmpdir, check=False, timeout=args.timeout)
            if result and result.returncode != 0:
                print(f"Smoke test failed:\n{result.stderr}", file=sys.stderr)
                sys.exit(1)
            print("Smoke test OK")
            if result.stdout:
                print(result.stdout.strip())
        elif args.pm == "cargo":
            result = run(["cargo", "check"], tmpdir, check=False, timeout=args.timeout)
            if result and result.returncode != 0:
                print(f"Cargo check failed:\n{result.stderr}", file=sys.stderr)
                sys.exit(1)
            print("Cargo check OK")

        elapsed = time.time() - start_time
        print(f"\nSuccess in {elapsed:.1f}s.")
    except subprocess.TimeoutExpired:
        print(f"\nFailed: operation timed out after {args.timeout}s", file=sys.stderr)
        sys.exit(1)
    except subprocess.CalledProcessError as exc:
        print(f"\nFailed: command exited with status {exc.returncode}\n{exc.stderr or exc.stdout or ''}", file=sys.stderr)
        sys.exit(1)
    except (OSError, RuntimeError) as exc:
        print(f"\nFailed: {exc}", file=sys.stderr)
        sys.exit(1)
    finally:
        # Keep failed environments too: this preserves diagnostics without recursive cleanup.
        print(f"Temp dir retained for inspection: {tmpdir}")


if __name__ == '__main__':
    import oss_cli
    sys.argv.insert(1, 'quickstart')
    oss_cli.main()

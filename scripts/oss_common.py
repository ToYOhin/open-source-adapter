#!/usr/bin/env python3
"""Common CLI utilities shared across OSS adapter scripts."""

import argparse
import json
import sys


def dump_json(data) -> str:
    """Serialize data to pretty-printed JSON."""
    return json.dumps(data, ensure_ascii=False, indent=2)


def add_common_args(parser: argparse.ArgumentParser) -> None:
    """Add CLI arguments shared by most oss_* scripts."""
    parser.add_argument("--token", help="Personal access token for API rate limits")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    parser.add_argument("--no-cache", action="store_true", help="Skip local cache and always fetch from API")
    parser.add_argument("--offline", action="store_true", help="Offline mode: use cache only, no network requests")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print detailed progress and API stats")
    parser.add_argument("--gitlab-url", help="Base URL for self-hosted GitLab instance")
    add_output_args(parser, summary=True)
    parser.add_argument("--clear-cache", action="store_true", help="Clear local cache and exit")


def add_output_args(parser: argparse.ArgumentParser, summary: bool = False) -> None:
    parser.add_argument("--output", "-o", help="Write the full report to a file")
    parser.add_argument("--quiet", action="store_true", help="Suppress report stdout (requires --output)")
    if summary:
        parser.add_argument("--summary", action="store_true", help="Print compact JSON; --output retains full JSON")


def validate_output_args(parser: argparse.ArgumentParser, args) -> None:
    if args.quiet and not args.output:
        parser.error("--quiet requires --output")
    if args.quiet and getattr(args, "summary", False):
        parser.error("--quiet cannot be combined with --summary")


def write_output(text: str, path: str | None, quiet: bool = False, stdout_text: str | None = None) -> None:
    """Retain full evidence on disk, optionally emitting only a summary."""
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"\nSaved to: {path}", file=sys.stderr)
    if not quiet:
        print(text if stdout_text is None else stdout_text)

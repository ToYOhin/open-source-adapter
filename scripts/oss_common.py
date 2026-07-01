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
    parser.add_argument("--output", "-o", help="Write output to file")
    parser.add_argument("--clear-cache", action="store_true", help="Clear local cache and exit")


def write_output(text: str, path: str | None) -> None:
    """Print text to stdout and optionally write to file."""
    print(text)
    if path:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"\nSaved to: {path}", file=sys.stderr)

# Open Source Adapter

Codex skill and standard-library Python CLI for evaluating whether an open-source dependency is safe enough to adopt.

[![OSS Audit](https://github.com/ToYOhin/open-source-adapter/actions/workflows/oss-audit.yml/badge.svg?branch=master)](https://github.com/ToYOhin/open-source-adapter/actions/workflows/oss-audit.yml)
[![Release](https://img.shields.io/github/v/release/ToYOhin/open-source-adapter?sort=semver)](https://github.com/ToYOhin/open-source-adapter/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## Why Use It

Open Source Adapter gives Codex a repeatable adoption workflow before a third-party library enters your codebase:

- evaluate repository health, license fit, governance, maintenance, and risk
- compare alternatives with Markdown, JSON, or CSV output
- run CVE checks, GitHub security posture audits, and minimal SBOM generation
- smoke-test a package in a temporary environment
- generate thin adapter-layer templates for common languages

Runtime code uses only the Python standard library.

## Quick Start

```powershell
python scripts\oss_cli.py eval https://github.com/axios/axios --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
python scripts\oss_cli.py compare https://github.com/axios/axios https://github.com/nodejs/undici --format csv --output compare.csv
python scripts\oss_cli.py security batch-osv PyPI requests
```

## Capabilities

| Command | Purpose |
|---|---|
| `eval` | Score a GitHub or GitLab repository across License, Activity, Community, Governance, and Risk |
| `score` | Re-score with custom weights or built-in `default`, `enterprise`, and `startup` presets |
| `compare` | Rank multiple repositories and export Markdown, JSON, or CSV |
| `analyze` | Extract README/CHANGELOG signals and assess maintenance status |
| `security` | Query OSV, audit GitHub security posture, or generate a minimal SBOM |
| `quickstart` | Install a package in a temp directory and run a smoke test |
| `integrate` | Generate adapter scaffolding for TypeScript, JavaScript, Python, Go, or Rust |

Direct script entrypoints remain available under `scripts/`, while `scripts/oss_cli.py` is the recommended unified interface.

## Codex Skill Layout

`SKILL.md` routes user intent into focused prompt templates:

| Intent | File |
|---|---|
| Evaluate, score, compare | `prompts/01-evaluate.md` |
| Security, CVE, SBOM | `prompts/02-security.md` |
| README, CHANGELOG, maintenance | `prompts/03-analyze.md` |
| Quickstart, adapter generation | `prompts/04-integrate.md` |
| Maintenance, upgrade, rollback | `prompts/05-maintain.md` |

Examples live in `examples/`, reusable background material lives in `references/`, and regression tests live in `tests/`.

## Examples

Machine-readable sample outputs:

- [`examples/eval-requests.json`](examples/eval-requests.json): point-in-time output from `python scripts\oss_cli.py eval https://github.com/psf/requests --json`.
- [`examples/compare-http-clients.csv`](examples/compare-http-clients.csv): point-in-time output from `python scripts\oss_cli.py compare https://github.com/axios/axios https://github.com/nodejs/undici --format csv`.

Scores and repository metadata can drift; rerun the commands before making an adoption decision.

## Maintainer Handoff

Long-term maintenance notes live under `docs/` so the repository root stays focused:

- [`docs/maintenance-handoff.md`](docs/maintenance-handoff.md) records the current source-of-truth paths, verification checklist, release flow, and next-task options.
- [`docs/new-conversation-prompt.md`](docs/new-conversation-prompt.md) is a compact prompt for continuing maintenance in a fresh Codex window.
- [`docs/roadmap.md`](docs/roadmap.md) outlines the open-source improvement path.

## Quality

```powershell
python -m pytest tests/ -q
```

Current baseline: 194 tests across Python 3.11, 3.12, and 3.14 in GitHub Actions.

Coverage includes scoring boundaries, platform adapters, CLI dispatch, compare JSON/CSV rendering, example fixture validation, cache behavior, README/CHANGELOG extraction, and security report regressions.

## Install As A Local Skill

```powershell
xcopy /E /I open-source-adapter %USERPROFILE%\.codex\skills\open-source-adapter
```

On macOS or Linux:

```bash
cp -r open-source-adapter ~/.codex/skills/open-source-adapter
```

## Release

Current release: [`v0.1.1`](https://github.com/ToYOhin/open-source-adapter/releases/tag/v0.1.1).

See [`CHANGELOG.md`](CHANGELOG.md), [`RELEASE_NOTES.md`](RELEASE_NOTES.md), [`SECURITY.md`](SECURITY.md), and [`CONTRIBUTING.md`](CONTRIBUTING.md).

## License

MIT

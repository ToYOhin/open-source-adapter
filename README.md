# Open Source Adapter

Codex skill and standard-library Python CLI for evaluating whether an open-source dependency is safe enough to adopt.

[![OSS Audit](https://github.com/ToYOhin/open-source-adapter/actions/workflows/oss-audit.yml/badge.svg?branch=master)](https://github.com/ToYOhin/open-source-adapter/actions/workflows/oss-audit.yml)
[![Release](https://img.shields.io/github/v/release/ToYOhin/open-source-adapter?sort=semver)](https://github.com/ToYOhin/open-source-adapter/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![简体中文说明](https://img.shields.io/badge/%E7%AE%80%E4%BD%93%E4%B8%AD%E6%96%87-%E8%AF%B4%E6%98%8E-E34F26?style=for-the-badge)](read.md#简体中文)

**简体中文用户：** [查看中文说明](read.md#简体中文)

English: [Read the English guide](read.md#english)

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

For a concise decision with full evidence saved:

```powershell
python scripts\oss_cli.py eval https://github.com/axios/axios --summary --output eval.json
python scripts\oss_cli.py score --from-eval eval.json --preset enterprise --summary
python scripts\oss_cli.py security pypi requests --version 2.31.0 --json
```

Use `--quiet --output report.json` with `--json` to save eval/score/analyze reports without printing them. Compare also supports `--quiet`. Diagnostics remain on stderr. Always inspect exit status; incomplete queries are not clean results. Sample versions illustrate syntax, not adoption recommendations. See the [output contract](docs/output-contract.md).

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

## Documentation

- [简体中文说明](read.md#简体中文)
- [English guide](read.md#english)
- [Public roadmap](docs/roadmap.md)
- [Project structure and flowcharts](docs/architecture.md)
- [Related tools and GPT analysis methods](docs/comparison.md)
- [Machine output and failure contract](docs/output-contract.md)
- [Contributing guide](CONTRIBUTING.md)
- [Security policy](SECURITY.md)

## Quality

```powershell
python -m pytest tests/ -q
```

GitHub Actions tests Python 3.11, 3.12, and 3.14. Tests isolate their disk cache and block unmocked network calls. Run the command above for the current count.

Coverage includes scoring boundaries, platform adapters, CLI dispatch, compare JSON/CSV rendering, example fixture validation, cache behavior, README/CHANGELOG extraction, and security report regressions.

## Install As A Local Skill

```powershell
git clone https://github.com/ToYOhin/open-source-adapter.git
cd open-source-adapter
$destination = "$env:USERPROFILE\.codex\skills\open-source-adapter"
New-Item -ItemType Directory -Force $destination
Copy-Item -Recurse -Force .\* $destination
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

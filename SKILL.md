---
name: open-source-adapter
description: Evaluate, integrate, adapt, and maintain open-source projects in your codebase. Use when the user wants to use a GitHub repo, GitLab repo, npm package, Python library, or any third-party open-source project. Triggers include open-source evaluation, dependency audit, CVE scan, SBOM, project comparison, integration adapter, maintenance plan, library adoption, and whether a dependency is trustworthy.
---

# Open Source Adapter

Help users evaluate, audit, experiment with, integrate, and maintain third-party open-source projects before adopting them in their own codebases.

## Principles

- Evaluate before integrating.
- Score across five dimensions: License, Activity, Community, Governance, and Risk.
- Prefer package-manager installation over source copying or submodules.
- Put a thin adapter layer between business code and third-party APIs.
- Verify the smallest working integration after adoption.
- Audit known vulnerabilities, transitive dependency risk, and generated artifacts.
- Record technical debt, adoption rationale, and replacement options.

## Intent Routing

| Intent | Prompt | Keywords |
|--------|--------|----------|
| Evaluate, score, or compare projects | `prompts/01-evaluate.md` | evaluate, score, compare, trustworthy, choose |
| Security audit, CVE, SBOM | `prompts/02-security.md` | security, CVE, vulnerability, SBOM, risk |
| README/CHANGELOG and maintenance analysis | `prompts/03-analyze.md` | README, CHANGELOG, maintenance, docs |
| Quickstart experiment or adapter generation | `prompts/04-integrate.md` | integrate, adapter, install, quickstart |
| Maintenance, upgrade, rollback, tech debt | `prompts/05-maintain.md` | maintain, upgrade, version, rollback, debt |

## Script Reference

| Script | Purpose | Key Options |
|--------|---------|-------------|
| `oss_eval.py <url>` | Five-dimension evaluation and A-F grade through GitHub/GitLab adapters | `--json`, `--token`, `--output`, `--no-cache`, `--clear-cache`, `--gitlab-url` |
| `oss_score.py <url>` | Custom weights, presets, batch scoring, re-score from JSON | `--weights`, `--preset`, `--batch`, `--from-eval`, `--no-cache` |
| `oss_compare.py <urls...>` | Multi-project comparison and recommendation | `--from-file`, `--recommend`, `--json`, `--format csv`, `--no-cache` |
| `oss_analyze.py <url>` | README/CHANGELOG extraction and maintenance status | `--json`, `--token`, `--no-cache` |
| `oss_security.py github <repo>` | GitHub security posture audit | `--token` |
| `oss_security.py pypi/npm <pkg>` | CVE lookup | `--version` |
| `oss_security.py batch-osv <eco> <pkgs...>` | Batch OSV lookup | package names |
| `oss_security.py sbom <path>` | Minimal SBOM generation | `--pm pip/npm/pnpm/yarn/cargo/uv` |
| `oss_quickstart.py <pm> <pkg>` | Temporary install and smoke test | `--import-test`, `--timeout`, `--no-venv` |
| `oss_integrate.py` | Generate adapter-layer templates | `--language`, `--package`, `--adapter-name` |
| `oss_platform.py` | Internal GitHub/GitLab adapter layer | used by eval/analyze/compare |
| `oss_scoring.py` | Internal scoring primitives and `ScoreDimension` | used by eval/score/compare |
| `oss_cache.py` | Internal local disk cache with TTL/LRU/fallback support | used by adapters |

## Quick Start

```powershell
python scripts\oss_cli.py eval https://github.com/axios/axios --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
python scripts\oss_cli.py analyze https://github.com/axios/axios --json
python scripts\oss_cli.py security batch-osv PyPI requests
```

## Tests

```powershell
python -m pytest tests/ -q
```

Current baseline: 192 tests.

Coverage includes:
- grade boundaries and five scoring functions
- Stage 9 adapter-only guard tests for `oss_eval.py`
- Stage 10 scoring-module split guard tests
- compare JSON/CSV rendering and CSV CLI routing
- scoring presets and JSON re-scoring
- cache TTL, offline fallback, LRU, and corrupt-file tolerance
- README/CHANGELOG extraction and offline analyze regressions
- GitHub/GitLab platform adapters
- unified CLI dispatch
- security report regressions and encoding-safe output

## Reference Material

- Integration patterns: `references/integration-patterns.md`
- License quick reference: `references/license-cheatsheet.md`

## Do Not

- Integrate a dependency without evaluating it first.
- Introduce production dependencies without a security audit.
- Copy third-party source code into business code without recording source and version.
- Ignore license compatibility, especially copyleft licenses.
- Let business code depend directly on volatile third-party APIs when an adapter is practical.
- Skip upgrade, rollback, and technical-debt notes for important dependencies.

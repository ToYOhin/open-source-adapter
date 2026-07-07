# Open Source Adapter

Codex Skill for evaluating, integrating, adapting, and maintaining open-source projects in your codebase.

## What It Does

This skill guides Codex through a structured workflow when you want to use any third-party open-source library:

1. **Evaluate** - Assess project health, license compatibility, security posture, and maintenance activity
2. **Audit** - Scan for known CVEs, generate SBOM, check GitHub security practices
3. **Analyze** - Auto-extract README/CHANGELOG info, check maintenance status
4. **Experiment** - Quick-install in a temp directory and smoke-test core functionality
5. **Integrate** - Generate a thin adapter/wrapper layer to isolate your business code from the library
6. **Maintain** - Version locking strategy, upgrade monitoring, rollback plans, and technical debt tracking

## Scripts

| Script | Purpose |
|---|---|
| `scripts/oss_eval.py` | Evaluate a GitHub/GitLab repo through the platform adapter layer |
| `scripts/oss_score.py` | Custom-weight scoring, preset scoring, batch eval, re-score from JSON |
| `scripts/oss_compare.py` | Multi-project comparison, ranking, auto-recommendation, JSON/CSV output |
| `scripts/oss_analyze.py` | Auto-extract README/CHANGELOG, assess maintenance status |
| `scripts/oss_security.py` | CVE scanning (OSV), GitHub security audit, SBOM generation |
| `scripts/oss_quickstart.py` | Quick-install + smoke test in temp dir (npm/pnpm/yarn/pip/uv/cargo) |
| `scripts/oss_integrate.py` | Auto-generate adapter layer templates (ts/js/py/go/rs) |
| `scripts/oss_scoring.py` | Shared scoring primitives used by eval and score |
| `scripts/oss_cache.py` | Local disk cache with TTL (used internally by other scripts) |

## Quick Start

```bash
# 1. Evaluate a GitHub project
python scripts/oss_eval.py https://github.com/axios/axios --output eval.md

# 2. Score with an adoption preset
python scripts/oss_cli.py score https://github.com/axios/axios --preset enterprise --json

# 2b. Compare multiple projects as CSV
python scripts/oss_cli.py compare --from-file urls.txt --format csv --output compare.csv

# 3. Check for CVEs
python scripts/oss_security.py npm lodash

# 4. Analyze README and maintenance status
python scripts/oss_analyze.py https://github.com/axios/axios --json

# 5. Smoke-test in temp directory
python scripts/oss_quickstart.py npm axios --import-test "const axios = require('axios'); console.log(axios.VERSION)"

# 6. Generate adapter layer
python scripts/oss_integrate.py --project . --language ts --package axios --adapter-name http-client
```

## Prompt Templates

`SKILL.md` is a thin router. Detailed prompt templates are split by user intent in `prompts/`:

| Intent | File |
|--------|------|
| Evaluate / Score / Compare | `prompts/01-evaluate.md` |
| Security / CVE / SBOM | `prompts/02-security.md` |
| README / CHANGELOG / Maintenance | `prompts/03-analyze.md` |
| Quickstart / Integration | `prompts/04-integrate.md` |
| Maintenance / Version / Tech-debt | `prompts/05-maintain.md` |

## CI/CD

`.github/workflows/oss-audit.yml` runs on every PR:
- pytest (192 tests across Python 3.11/3.12/3.14)
- smoke tests for `oss_eval`, `oss_analyze`, `oss_security`

## Tests

```bash
python -m pytest tests/ -v
```

Coverage: grade boundaries, adapter-only eval enforcement, governance edge cases, weight normalization and presets, compare JSON/CSV rendering, cache TTL, README/CHANGELOG extraction, unified CLI dispatch, and security report regressions.

## Release

Current release: [`v0.1.0`](https://github.com/ToYOhin/open-source-adapter/releases/tag/v0.1.0).

See [`CHANGELOG.md`](CHANGELOG.md), [`RELEASE_NOTES.md`](RELEASE_NOTES.md), [`SECURITY.md`](SECURITY.md), and [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Installation

Copy this folder into your Codex skills directory:

```bash
# Windows
xcopy /E /I open-source-adapter %USERPROFILE%\.codex\skills\open-source-adapter

# macOS / Linux
cp -r open-source-adapter ~/.codex/skills/open-source-adapter
```

## Project Structure

See [`PROJECT_STRUCTURE.md`](PROJECT_STRUCTURE.md) for a full index of files, functions, and test coverage.

## License

MIT

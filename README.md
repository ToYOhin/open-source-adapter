# Open Source Adapter

Codex Skill for evaluating, integrating, adapting, and maintaining open-source projects in your codebase.

## What It Does

This skill guides Codex through a structured workflow when you want to use any third-party open-source library:

1. **Evaluate** - Assess project health, license compatibility, security posture, and maintenance activity
2. **Audit** - Scan for known CVEs, generate SBOM, check GitHub security practices
3. **Experiment** - Quick-install in a temp directory and smoke-test core functionality
4. **Integrate** - Generate a thin adapter/wrapper layer to isolate your business code from the library
5. **Maintain** - Version locking strategy, upgrade monitoring, rollback plans, and technical debt tracking

## Scripts

| Script | Purpose |
|---|---|
| `scripts/oss_eval.py` | Evaluate a GitHub repo (stars, activity, license, security governance) |
| `scripts/oss_security.py` | CVE scanning (OSV), GitHub security audit, SBOM generation |
| `scripts/oss_quickstart.py` | Quick-install + smoke test in temp dir (supports npm/pnpm/yarn/pip/uv/cargo) |
| `scripts/oss_integrate.py` | Auto-generate adapter layer templates (ts/js/py/go/rs) |

## Quick Start

```bash
# 1. Evaluate a GitHub project
python scripts/oss_eval.py https://github.com/axios/axios --output eval.md

# 2. Check for CVEs
python scripts/oss_security.py npm lodash

# 3. Smoke-test in temp directory
python scripts/oss_quickstart.py npm axios --import-test "const axios = require('axios'); console.log(axios.VERSION)"

# 4. Generate adapter layer
python scripts/oss_integrate.py --project . --language ts --package axios --adapter-name http-client
```

## Installation

Copy this folder into your Codex skills directory:

```bash
# Windows
xcopy /E /I open-source-adapter %USERPROFILE%\.codex\skills\open-source-adapter

# macOS / Linux
cp -r open-source-adapter ~/.codex/skills/open-source-adapter
```

## License

MIT

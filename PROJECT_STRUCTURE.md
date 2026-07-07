# open-source-adapter Project Structure

Updated: 2026-07-03

Current local verification target:

```powershell
python -m pytest tests/ -q
# 192 passed
```

## Directory Overview

```text
open-source-adapter/
|-- .github/
|   |-- ISSUE_TEMPLATE/
|   |-- dependabot.yml
|   |-- pull_request_template.md
|   `-- workflows/oss-audit.yml
|-- agents/openai.yaml
|-- examples/
|-- prompts/
|-- references/
|-- scripts/
|   |-- oss_analyze.py
|   |-- oss_cache.py
|   |-- oss_cli.py
|   |-- oss_common.py
|   |-- oss_compare.py
|   |-- oss_eval.py
|   |-- oss_integrate.py
|   |-- oss_platform.py
|   |-- oss_quickstart.py
|   |-- oss_score.py
|   |-- oss_scoring.py
|   `-- oss_security.py
|-- tests/
|-- CHANGELOG.md
|-- CODE_OF_CONDUCT.md
|-- CONTRIBUTING.md
|-- README.md
|-- RELEASE_NOTES.md
|-- ROADMAP.md
|-- SECURITY.md
`-- SKILL.md
```

## Script Line Counts

| File | Lines |
|------|------:|
| `oss_integrate.py` | 473 |
| `oss_security.py` | 455 |
| `oss_platform.py` | 344 |
| `oss_score.py` | 341 |
| `oss_analyze.py` | 333 |
| `oss_eval.py` | 333 |
| `oss_compare.py` | 303 |
| `oss_scoring.py` | 236 |
| `oss_quickstart.py` | 157 |
| `oss_cache.py` | 144 |
| `oss_cli.py` | 72 |
| `oss_common.py` | 25 |

## Current Architecture

- `oss_cli.py` is the unified command dispatcher.
- `oss_eval.py` owns evaluation orchestration, JSON/Markdown rendering, and compatibility re-exports.
- `oss_scoring.py` owns scoring primitives: `ScoreDimension`, `GRADE_THRESHOLDS`, `calc_grade`, `days_since`, and the five `score_*` functions.
- `oss_platform.py` owns GitHub/GitLab URL parsing, API access, cache access, token resolution, and offline behavior.
- `oss_score.py` imports scoring primitives from `oss_scoring.py` and keeps custom-weight/preset scoring.
- `oss_compare.py` delegates weighted evaluation to `oss_score.evaluate_with_weights()` and renders Markdown, JSON, or CSV.
- `oss_analyze.py` compatibility helpers use platform adapters for README/CHANGELOG fetching.

## Test Coverage Map

| Test File | Focus |
|-----------|-------|
| `test_oss_eval.py` | grade boundaries, scoring behavior, Stage 9 adapter-only guard, Stage 10 scoring-module split |
| `test_oss_score.py` | weight parsing, presets, JSON re-scoring |
| `test_oss_compare.py` | ranking, recommendations, Markdown/JSON/CSV rendering, CSV CLI routing, `evaluate_repo` dispatch |
| `test_oss_analyze.py` | README/CHANGELOG extraction, maintenance status, offline CLI regression |
| `test_oss_security.py` | GitHub token resolution, encoding-safe security output |
| `test_oss_platform.py` | URL parsing, GitHub/GitLab adapter routing, GitLab mock responses |
| `test_oss_platform_token.py` | token resolution and API stats |
| `test_oss_cache*.py` | TTL, offline fallback, LRU, corrupt-file tolerance |
| `test_oss_cli.py` | unified CLI dispatch and argv restoration |

## Common Verification

```powershell
python -m pytest tests/ -q
python scripts\oss_cli.py eval https://github.com/axios/axios --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
python scripts\oss_cli.py security batch-osv PyPI requests
```

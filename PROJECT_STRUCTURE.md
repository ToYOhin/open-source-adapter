# open-source-adapter Project Structure

Updated: 2026-07-02

Current local verification:

```powershell
python -m pytest tests/ -q
# 176 passed
```

## Directory Overview

```text
open-source-adapter/
|-- .github/workflows/oss-audit.yml
|-- agents/openai.yaml
|-- examples/
|-- prompts/
|   |-- 01-evaluate.md
|   |-- 02-security.md
|   |-- 03-analyze.md
|   |-- 04-integrate.md
|   `-- 05-maintain.md
|-- references/
|-- scripts/
|   |-- oss_analyze.py      # README/CHANGELOG extraction and maintenance analysis
|   |-- oss_cache.py        # local disk cache
|   |-- oss_cli.py          # unified CLI dispatcher
|   |-- oss_common.py       # shared CLI/output helpers
|   |-- oss_compare.py      # multi-repo comparison and recommendation
|   |-- oss_eval.py         # five-dimension evaluation via platform adapters
|   |-- oss_integrate.py    # adapter template generation
|   |-- oss_platform.py     # GitHub/GitLab platform adapters
|   |-- oss_quickstart.py   # temp install and smoke test
|   |-- oss_score.py        # custom weights, presets, batch scoring
|   `-- oss_security.py     # OSV/CVE, SBOM, GitHub security audit
|-- tests/
|-- README.md
|-- ROADMAP.md
|-- SKILL.md
|-- NEXT_STAGE_PROMPT.md
`-- PROJECT_STRUCTURE.md
```

## Script Line Counts

| File | Lines |
|------|------:|
| `oss_eval.py` | 563 |
| `oss_integrate.py` | 473 |
| `oss_security.py` | 455 |
| `oss_platform.py` | 344 |
| `oss_score.py` | 339 |
| `oss_analyze.py` | 333 |
| `oss_compare.py` | 252 |
| `oss_quickstart.py` | 157 |
| `oss_cache.py` | 144 |
| `oss_cli.py` | 72 |
| `oss_common.py` | 25 |

## Current Architecture

- `oss_eval.py` no longer performs direct GitHub HTTP calls. Repository data is fetched through `oss_platform.create_adapter()`.
- `oss_platform.py` owns GitHub/GitLab URL parsing, API access, cache access, token resolution, and offline behavior.
- `oss_score.py` reuses scoring functions and supports `--preset default|enterprise|startup`.
- `oss_compare.py` delegates evaluation to `oss_score.evaluate_with_weights()`.
- `oss_analyze.py` compatibility helpers `fetch_readme()` and `fetch_changelog()` now use platform adapters too.

## Test Coverage Map

| Test File | Focus |
|-----------|-------|
| `test_oss_eval.py` | grade boundaries, five scoring functions, Stage 9 adapter-only source guards |
| `test_oss_score.py` | weight parsing, presets, JSON re-scoring |
| `test_oss_compare.py` | ranking, recommendations, rendering, `evaluate_repo` dispatch |
| `test_oss_analyze.py` | README/CHANGELOG extraction, maintenance status, offline CLI regression |
| `test_oss_security.py` | GitHub token resolution, encoding-safe security output |
| `test_oss_platform.py` | URL parsing, GitHub/GitLab adapter routing, GitLab mock responses |
| `test_oss_platform_token.py` | token resolution and API stats |
| `test_oss_cache*.py` | TTL, offline fallback, LRU, corrupt-file tolerance |
| `test_oss_cli.py` | unified CLI dispatch and argv restoration |

## Common Verification

```powershell
python -m pytest tests/ -q
python scripts\oss_eval.py https://github.com/axios/axios --json
python scripts\oss_eval.py https://gitlab.com/gitlab-org/gitlab-runner --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
python scripts\oss_cli.py security batch-osv PyPI requests
```

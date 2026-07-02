# open-source-adapter Stage 9 Handoff Prompt

## Current State (Verified Locally)

- **Repo**: `H:\codex-output\open-source-adapter-tmp`
- **Remote**: `https://github.com/ToYOhin/open-source-adapter` (PRIVATE)
- **Base commit before Stage 9**: `daaeac1`
- **Local tests**: `python -m pytest tests/ -q` -> `176 passed`
- **Local Python**: 3.14.2
- **Stage 9 goal**: remove the old direct GitHub API path from `oss_eval.py` and keep evaluation routed through `oss_platform` adapters.

## What Stage 9 Changed

- `scripts/oss_eval.py`
  - Removed legacy `github_api()` helper.
  - Removed direct `socket`, `urllib`, and `oss_cache` imports.
  - Kept `evaluate()` data fetching on the adapter API.
  - Reduced file length to 563 lines.

- `scripts/oss_analyze.py`
  - Removed dependency on `oss_eval.github_api`.
  - Kept `fetch_readme()` and `fetch_changelog()` as compatibility helpers, now backed by `create_adapter()`.

- `scripts/oss_score.py`
  - Removed stale `github_api` and unused direct network imports.

- `scripts/oss_compare.py`
  - Removed stale `github_api` and unused scoring imports.

- `tests/test_oss_eval.py`
  - Added adapter-only source guard tests for `oss_eval.py`.

## Verified Commands

Run from repo root:

```powershell
cd H:\codex-output\open-source-adapter-tmp
python -m pytest tests/ -q
python scripts\oss_eval.py https://github.com/axios/axios --json
python scripts\oss_eval.py https://gitlab.com/gitlab-org/gitlab-runner --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
```

Expected:

- `pytest`: `176 passed`
- GitHub eval: JSON output, Grade A for axios in current snapshot
- GitLab eval: JSON output for `gitlab-org/gitlab-runner`
- Score preset: JSON output, no import regression

## Next Step: Stage 10

Split scoring logic out of `oss_eval.py`.

Scope:

1. Create `scripts/oss_scoring.py`.
2. Move these pure scoring functions and supporting constants/classes only if needed:
   - `GRADE_THRESHOLDS`
   - `calc_grade`
   - `score_license`
   - `score_activity`
   - `score_community`
   - `score_governance`
   - `score_risk`
3. Keep public behavior compatible for existing imports from `oss_eval.py`.
4. Update `oss_score.py` imports to use the new module where sensible.
5. Keep Stage 9 adapter-only tests green.

Verification:

```powershell
python -m pytest tests/ -q
python scripts\oss_eval.py https://github.com/axios/axios --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
```

Do not start Stage 12 report/prompt expansion until Stage 10 is committed, pushed, CI-green, and synced to the local skill mirror.

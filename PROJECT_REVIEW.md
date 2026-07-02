# open-source-adapter Project Review

## Current Conclusion

As of Stage 9, the project is a usable Codex skill and CLI toolkit for evaluating, auditing, analyzing, comparing, and integrating open-source dependencies.

Current verified baseline:
- Local tests: `176 passed`
- Local Python used for verification: 3.14.2
- CI target: Python 3.11 / 3.12 / 3.14
- Remote: `https://github.com/ToYOhin/open-source-adapter` (private)
- Local skill mirror: `C:\Users\HP\.codex\skills\open-source-adapter`

## Completed Improvements

1. Unified CLI
   - `oss_cli.py` dispatches `eval`, `score`, `compare`, `analyze`, `security`, `integrate`, and `quickstart`.
   - Existing script entrypoints remain compatible thin wrappers.

2. CLI and CI stabilization
   - Fixed Python 3.11/3.12 CI failures caused by missing `Any` import.
   - Fixed real CLI crashes for score presets, analyze offline mode, and GitHub security token resolution.
   - Added encoding-safe security output for Windows default consoles.

3. Stage 9 API-layer unification
   - Removed the legacy `oss_eval.py` `github_api()` helper.
   - Removed direct `socket`, `urllib`, and `oss_cache` imports from `oss_eval.py`.
   - Kept evaluation data fetching behind `oss_platform` adapters.
   - Updated `oss_analyze.py` compatibility helpers to use `create_adapter()`.
   - Removed stale `github_api` imports from `oss_score.py` and `oss_compare.py`.

4. Test hardening
   - Added adapter-only source guard tests for `oss_eval.py`.
   - Current coverage includes scoring, cache behavior, platform adapters, unified CLI dispatch, security regressions, analyze regressions, and compare dispatch behavior.

## Remaining Gaps

### 1. `oss_eval.py` still has too many responsibilities

It now uses the unified adapter layer, but still owns:
- output dataclasses
- date helpers
- scoring functions
- evaluation orchestration
- CLI rendering

Stage 10 should split pure scoring logic into `scripts/oss_scoring.py`.

### 2. `oss_score.py` and `oss_eval.py` still overlap

`oss_score.evaluate_with_weights()` and `oss_eval.evaluate()` still share similar dimension-building logic. Keep Stage 10 conservative: split scoring first, then consider orchestration cleanup later.

### 3. GitLab scoring remains conservative

GitLab evaluation runs end to end, but governance/license fields can be lower because GitLab API metadata differs from GitHub metadata. Later stages can improve GitLab-specific mapping.

### 4. Prompt JSON integration is not closed-loop yet

`prompts/01-evaluate.md` does not fully explain how agents should consume `oss_eval.py --json` or `oss_compare.py --json`. This is a Stage 12 concern.

## Recommended Next Stage

Stage 10: split scoring module.

Target changes:
- Create `scripts/oss_scoring.py`.
- Move `GRADE_THRESHOLDS`, `calc_grade`, and the five `score_*` functions.
- Keep `oss_eval.py` re-exports so existing tests and external imports remain compatible.
- Update `oss_score.py` imports where appropriate.
- Keep all 176 tests passing.

Verification:

```powershell
python -m pytest tests/ -q
python scripts\oss_eval.py https://github.com/axios/axios --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
```

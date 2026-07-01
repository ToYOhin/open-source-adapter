# open-source-adapter Stage 8 Handoff Prompt

## Current State (Verified)

- **Git repo**: H:\codex-output\open-source-adapter-tmp (master, pushed)
- **Remote**: https://github.com/ToYOhin/open-source-adapter (PRIVATE, commit e535b1f)
- **Tests**: 126 passed (python -m pytest tests/ -v)
- **Local skill**: C:\Users\HP\.codex\skills\open-source-adapter\

## File Inventory

| Category | Files (lines) |
|----------|--------------|
| Scripts | oss_eval.py (706), oss_integrate.py (560), oss_security.py (527), oss_analyze.py (419), oss_platform.py (404), oss_score.py (401), oss_compare.py (298), oss_quickstart.py (175), oss_cache.py (171), oss_common.py (32) |
| Tests | test_oss_eval.py (271), test_oss_analyze.py (192), test_oss_cache.py (145), test_oss_score.py (137), test_oss_platform.py (118), test_oss_cache_advanced.py (101), test_oss_platform_token.py (43), test_oss_cache_offline.py (35), conftest.py (12) |
| Prompts | 01-evaluate.md (96), 05-maintain.md (75), 04-integrate.md (50), 02-security.md (47), 03-analyze.md (40) |
| Docs | PROJECT_REVIEW.md (65), PROJECT_STRUCTURE.md (117), README.md (92), SKILL.md (72) |

## What Was Done (Stage 7 + cleanup)

- GitLab adapter via oss_platform.py (GitHubAdapter + GitLabAdapter)
- Cache enhancements: get_with_fallback, prefetch, LRU size eviction
- Scoring presets (default/enterprise/startup) in oss_score.py
- Extracted oss_common.py for shared CLI args and output logic
- Removed dead parse_github_url from oss_eval.py
- Fixed BOM in oss_quickstart.py
- All 126 tests green

## Remaining Gaps (from PROJECT_REVIEW.md)

1. Dual API paths: oss_eval.py still has its own github_api() alongside oss_platform adapters. Should unify behind adapter.
2. Missing test coverage for compare: no test_oss_compare.py exists; stale imports have already slipped through once.
3. Six independent main() functions: could merge into a single sub-command CLI (oss_cli.py eval|compare|score|...).
4. Prompt templates not wired to JSON: prompts/*.md are human-facing; they do not describe how to feed oss_eval.py --json output into LLM workflows.
5. oss_eval.py still 706 lines: score_* functions could move to a dedicated oss_scoring.py to separate scoring logic from orchestration.

## Baseline Verification

Run before any change:

    cd H:\codex-output\open-source-adapter-tmp
    python -m pytest tests/ -v
    # Expected: 126 passed

## Next Step Options (pick one)

- **A. Close test gap**: add tests/test_oss_compare.py with mocked evaluate_repo calls.
- **B. Unify API layer**: refactor oss_eval.py to remove github_api() and route all data fetching through adapter methods; keep 126 tests passing.
- **C. Single CLI entry**: create scripts/oss_cli.py with subcommands (eval, score, compare, analyze, security, integrate) delegating to existing modules; backward-compat wrappers keep old entrypoints working.
- **D. Prompt JSON integration**: update prompts/01-evaluate.md to accept oss_eval.py --json payload as input and produce structured recommendations.
- **E. Report export**: add --format html|csv|sarif to oss_compare.py or oss_eval.py for CI artifacts.

## Constraints

- Pure stdlib + urllib.request; no new dependencies.
- GitHub behavior 100% backward compatible.
- All 126 existing tests must keep passing.
- Use Python to write files with Chinese content; avoid PowerShell Set-Content.

## Sync Commands

After committing and pushing:

    cd H:\codex-output\open-source-adapter-tmp
    git add -A
    git commit -m MSG_PLACEHOLDER
    git push origin master

    Copy-Item -Recurse -Force scripts\* C:\Users\HP\.codex\skills\open-source-adapter\scripts\
    Copy-Item -Recurse -Force tests\*     C:\Users\HP\.codex\skills\open-source-adapter\tests\
    Copy-Item -Recurse -Force prompts\*   C:\Users\HP\.codex\skills\open-source-adapter\prompts\
    Copy-Item -Force SKILL.md             C:\Users\HP\.codex\skills\open-source-adapter\SKILL.md
    Copy-Item -Force PROJECT_REVIEW.md    C:\Users\HP\.codex\skills\open-source-adapter\PROJECT_REVIEW.md
    Copy-Item -Force NEXT_STAGE_PROMPT.md  C:\Users\HP\.codex\skills\open-source-adapter\NEXT_STAGE_PROMPT.md
    Copy-Item -Force PROJECT_STRUCTURE.md  C:\Users\HP\.codex\skills\open-source-adapter\PROJECT_STRUCTURE.md

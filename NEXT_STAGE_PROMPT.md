# open-source-adapter Stage 11 Handoff Prompt

## Current State (Verified)

- **Git repo**: H:/codex-output/open-source-adapter-tmp (master, pushed)
- **Remote**: https://github.com/ToYOhin/open-source-adapter (PRIVATE, commit TBD)
- **Tests**: 166 passed (python -m pytest tests/ -v)
- **Local skill**: C:/Users/HP/.codex/skills/open-source-adapter/

## File Inventory

| Category | Files (lines) |
|----------|--------------|
| Scripts | oss_eval.py (706), oss_integrate.py (560), oss_security.py (527), oss_analyze.py (419), oss_platform.py (404), oss_score.py (401), oss_compare.py (302), oss_quickstart.py (175), oss_cli.py (96), oss_cache.py (171), oss_common.py (32) |
| Tests | test_oss_compare.py (315), test_oss_eval.py (271), test_oss_analyze.py (192), test_oss_cache.py (145), test_oss_score.py (137), test_oss_platform.py (118), test_oss_cache_advanced.py (101), test_oss_platform_token.py (43), test_oss_cache_offline.py (35), test_oss_cli.py (102), conftest.py (12) |
| Prompts | 01-evaluate.md (96), 05-maintain.md (75), 04-integrate.md (50), 02-security.md (47), 03-analyze.md (40) |
| Docs | PROJECT_STRUCTURE.md (117), ROADMAP.md (128), README.md (92), SKILL.md (72), PROJECT_REVIEW.md (65), NEXT_CONVERSATION_PROMPT.md (56) |

## What Was Done (Stage 11 - unified CLI)

- Created scripts/oss_cli.py (~96 lines) with 7 subcommands: eval, score, compare, analyze, security, integrate, quickstart
- All 7 old entrypoints converted to thin wrappers: their `if __name__ == "__main__"` blocks prepend subcommand name to sys.argv and delegate to oss_cli.main()
- oss_score.py was missing `if __name__ == "__main__"` block; appended thin wrapper
- Created tests/test_oss_cli.py with 13 tests covering help, unknown command, dispatch, and sys.argv restoration
- All 166 tests green (153 existing + 13 new)
- Backward compatibility verified: old entrypoints behave identically to oss_cli.py subcommands

## Remaining Gaps (from PROJECT_REVIEW.md + ROADMAP)

1. **Dual API paths**: oss_eval.py still has its own `github_api()` alongside oss_platform adapters. Should unify behind adapter.
2. **Missing test coverage**: oss_security.py (527 lines, 0 tests), oss_integrate.py (560 lines, 0 tests), oss_quickstart.py (175 lines, 0 tests).
3. **Prompt templates not wired to JSON**: prompts/*.md are human-facing; they do not describe how to feed oss_eval.py --json output into LLM workflows.
4. **oss_eval.py still 706 lines**: score_* functions could move to a dedicated oss_scoring.py to separate scoring logic from orchestration.

## Baseline Verification

Run before any change:

    cd H:/codex-output/open-source-adapter-tmp
    python -m pytest tests/ -v
    # Expected: 166 passed

    python scripts/oss_cli.py eval --help
    python scripts/oss_eval.py --help
    # Both should show oss_eval help

## Next Step Options (pick one)

- **A. Unify API layer (Stage 9, recommended)**: refactor oss_eval.py to remove `github_api()` and route all data fetching through adapter methods (GitHubAdapter/GitLabAdapter). Target oss_eval.py <= 600 lines. Keep all 166 tests passing.
- **B. Add missing tests**: create tests for oss_security.py (CVE/SBOM logic) or oss_integrate.py (adapter template generation). Target 180+ total tests.
- **C. Prompt JSON integration**: update prompts/01-evaluate.md to accept oss_eval.py --json payload as input and produce structured LLM recommendations.
- **D. Report export**: add --format html|csv|sarif to oss_compare.py or oss_eval.py for CI artifacts, pure stdlib.
- **E. Split scoring modules (Stage 10)**: extract score_license/activity/community/governance/risk from oss_eval.py into oss_scoring.py. Target oss_eval.py <= 500 lines.

## Constraints

- Pure stdlib + urllib.request; no new dependencies.
- GitHub behavior 100% backward compatible.
- All 166 existing tests must keep passing.
- Use Python to write files with Chinese content; avoid PowerShell Set-Content.

## Sync Commands

After committing and pushing:

    cd H:/codex-output/open-source-adapter-tmp
    git add -A
    git commit -m MSG_PLACEHOLDER
    git push origin master

    Copy-Item -Recurse -Force scripts/* C:/Users/HP/.codex/skills/open-source-adapter/scripts/
    Copy-Item -Recurse -Force tests/*     C:/Users/HP/.codex/skills/open-source-adapter/tests/
    Copy-Item -Recurse -Force prompts/*   C:/Users/HP/.codex/skills/open-source-adapter/prompts/
    Copy-Item -Force SKILL.md             C:/Users/HP/.codex/skills/open-source-adapter/SKILL.md
    Copy-Item -Force PROJECT_REVIEW.md    C:/Users/HP/.codex/skills/open-source-adapter/PROJECT_REVIEW.md
    Copy-Item -Force NEXT_STAGE_PROMPT.md  C:/Users/HP/.codex/skills/open-source-adapter/NEXT_STAGE_PROMPT.md
    Copy-Item -Force PROJECT_STRUCTURE.md  C:/Users/HP/.codex/skills/open-source-adapter/PROJECT_STRUCTURE.md
    Copy-Item -Force ROADMAP.md           C:/Users/HP/.codex/skills/open-source-adapter/ROADMAP.md
    Copy-Item -Force NEXT_CONVERSATION_PROMPT.md C:/Users/HP/.codex/skills/open-source-adapter/NEXT_CONVERSATION_PROMPT.md

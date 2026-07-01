# open-source-adapter Stage 7 Fix Handoff Prompt

## Current State (Verified ? Stage 7 ???????)

- **Git repo**: H:\codex-output\open-source-adapter-tmp (master, pushed to origin)
- **Remote**: https://github.com/ToYOhin/open-source-adapter (commit cafd140, PRIVATE)
- **Tests**: 126 passed (python -m pytest tests/ -v)
- **Stage 7 ????**: resolve_token()?API_STATS?offline ???get_offline()?check_github_security() ?? GitHubAdapter

## ????

### ?? / ????
- scripts/oss_platform.py ? ?? resolve_token()?API_STATS?reset_api_stats()?print_api_stats()?offline ??
- scripts/oss_cache.py ? ?? DEFAULT_TTL_* ???get_offline()
- scripts/oss_eval.py ? ?? --offline?--verbose?resolve_token()
- scripts/oss_analyze.py ? ??
- scripts/oss_compare.py ? ?? --offline?resolve_token()
- scripts/oss_score.py ? ?? --offline?--verbose?resolve_token()
- scripts/oss_security.py ? check_github_security() ?? GitHubAdapter
- tests/test_oss_platform_token.py ? 6 tests
- tests/test_oss_cache_offline.py ? 3 tests

### CLI ????
- oss_eval.py https://github.com/axios/axios --json ????
- oss_eval.py https://github.com/axios/axios --json --offline ???????????
- oss_compare.py --from-file urls.txt --recommend ??????

## Stage 8 ?????????

1. ??????: Bitbucket?Gitee?Codeberg ??????
2. ??????: ?? Markdown / SARIF / CSV ??????? CI artifact ???
3. ??? TUI: ? curses ??????????????????
4. ?????: ????????????????????
5. Web ????: ? http.server ???? REST API?????????

## Sync & Commit

cd H:\codex-output\open-source-adapter-tmp
Copy-Item -Recurse -Force scripts\* C:\Users\HP\.codex\skills\open-source-adapter\scripts\
Copy-Item -Recurse -Force tests\*     C:\Users\HP\.codex\skills\open-source-adapter\tests\
Copy-Item -Recurse -Force prompts\*   C:\Users\HP\.codex\skills\open-source-adapter\prompts\
Copy-Item -Force SKILL.md             C:\Users\HP\.codex\skills\open-source-adapter\SKILL.md
Copy-Item -Force PROJECT_STRUCTURE.md C:\Users\HP\.codex\skills\open-source-adapter\PROJECT_STRUCTURE.md
Copy-Item -Force NEXT_STAGE_PROMPT.md C:\Users\HP\.codex\skills\open-source-adapter\NEXT_STAGE_PROMPT.md
git add -A
git commit -m "fix: resolve token priority, offline mode, API stats, GitHubAdapter security"
git push origin master

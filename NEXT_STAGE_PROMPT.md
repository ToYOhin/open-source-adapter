# open-source-adapter Stage 8 Handoff Prompt

## Current State (Verified — Stage 7 已完成)

- **Git repo**: `H:\codex-output\open-source-adapter-tmp` (master, pushed to origin)
- **Remote**: https://github.com/ToYOhin/open-source-adapter (commit `fba3bda`)
- **Tests**: 96 passed (`python -m pytest tests/ -v`)
- **Stage 7 已完成**：GitLab API 适配、缓存增强（LRU / prefetch / fallback）、评分预设（default/enterprise/startup）

## Stage 7 成果摘要

### 新增 / 修改文件
- `scripts/oss_platform.py` — 平台抽象层（GitHubAdapter + GitLabAdapter）
- `scripts/oss_eval.py` — 集成 adapter，支持 `--gitlab-url`，GitLab Risk 降级
- `scripts/oss_analyze.py` — 集成 adapter，支持 `--gitlab-url`
- `scripts/oss_compare.py` — 支持混合平台 URL 列表
- `scripts/oss_score.py` — 新增 `--preset default/enterprise/startup`
- `scripts/oss_cache.py` — 新增 `get_with_fallback()`、`prefetch()`、`enforce_size_limit()`
- `tests/test_oss_platform.py` — 13 tests（URL 解析、adapter 创建、mock GitLab 响应）
- `tests/test_oss_cache_advanced.py` — 8 tests（fallback、prefetch、LRU 淘汰）
- `SKILL.md` / `prompts/01-evaluate.md` / `PROJECT_STRUCTURE.md` / `NEXT_STAGE_PROMPT.md` — 文档同步

### CLI 验证结果
- `oss_eval.py https://github.com/axios/axios --json` → 91.2 A（GitHub 行为 100% 兼容）
- `oss_eval.py https://gitlab.com/gitlab-org/gitlab-runner --json` → 57.2 E（GitLab 可用，Risk 降级 -10）
- `oss_compare.py --from-file urls.txt --recommend` — 混合平台代码路径已验证

## Stage 8 可选方向（待规划）

以下方向可根据实际需求择一推进：

1. **更多平台适配**：Bitbucket、Gitee、Codeberg 等平台支持。
2. **报告导出增强**：生成 Markdown / SARIF / CSV 格式报告，支持 CI artifact 上传。
3. **交互式 TUI**：用 `curses` 或纯文本菜单实现本地交互式评估向导。
4. **依赖图分析**：分析项目传递依赖树，标记高风险子依赖。
5. **Web 服务封装**：用 `http.server` 提供最小 REST API，供内部工具调用。

## Sync & Commit

```powershell
cd H:\codex-output\open-source-adapter-tmp
# 同步到本地 skill 目录
Copy-Item -Recurse -Force scripts\* C:\Users\HP\.codex\skills\open-source-adapter\scripts\
Copy-Item -Recurse -Force tests\*     C:\Users\HP\.codex\skills\open-source-adapter\tests\
Copy-Item -Recurse -Force prompts\*   C:\Users\HP\.codex\skills\open-source-adapter\prompts\
Copy-Item -Force SKILL.md             C:\Users\HP\.codex\skills\open-source-adapter\SKILL.md
Copy-Item -Force PROJECT_STRUCTURE.md C:\Users\HP\.codex\skills\open-source-adapter\PROJECT_STRUCTURE.md
Copy-Item -Force NEXT_STAGE_PROMPT.md C:\Users\HP\.codex\skills\open-source-adapter\NEXT_STAGE_PROMPT.md
# 提交并推送
git add -A
git commit -m "feat: add GitLab platform adapter, enhanced cache, scoring presets"
git push origin master
```

## Key Paths

| 路径 | 说明 |
|------|------|
| `H:\codex-output\open-source-adapter-tmp\scripts\` | 核心脚本目录 |
| `H:\codex-output\open-source-adapter-tmp\tests\` | 测试目录 |
| `H:\codex-output\open-source-adapter-tmp\prompts\` | Prompt 模板目录 |
| `H:\codex-output\open-source-adapter-tmp\SKILL.md` | 技能入口 |
| `C:\Users\HP\.codex\skills\open-source-adapter\` | 本地 skill 镜像 |

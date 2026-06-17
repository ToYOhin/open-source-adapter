# open-source-adapter Stage 7 Handoff Prompt

## Current State (Verified)

- **Git repo**: `H:\codex-output\open-source-adapter-tmp` (master, 1 commit ahead of origin)
- **Remote**: https://github.com/ToYOhin/open-source-adapter
- **Tests**: 96 passed (`python -m pytest tests/ -v`)
- **Local skill**: `C:\Users\HP\.codex\skills\open-source-adapter\` (已同步)
- **已完成 (P5 v2 + Stage 6)**:
  - 6 个核心脚本 + cache 模块
  - 96 个单元测试覆盖评分边界、权重归一化、cache TTL、README/CHANGELOG 提取
  - SKILL.md 拆分为 5 个 prompt 模板（`prompts/01-05-evaluate.md`）
  - GitHub Actions CI（`.github/workflows/oss-audit.yml`）
- **Git 状态**：本地 commit 已做，`git push` 因本地代理未运行暂时失败，可稍后重试

## Stage 7 目标：多平台支持与缓存优化

### Task 1: GitLab API 适配

**Why**
当前所有脚本硬编码 GitHub API。企业内网或开源项目大量使用 GitLab（gitlab.com / 自建实例），需要统一的平台抽象。

**Plan**
1. 新增 `scripts/oss_platform.py` — 平台抽象层：
   - 定义 `PlatformAdapter` 协议/抽象类，统一方法：`fetch_repo_info()`, `fetch_readme()`, `fetch_changelog()`, `fetch_releases()`
   - 实现 `GitHubAdapter`（将现有 `oss_eval.py` / `oss_analyze.py` 中的 API 调用迁移至此）
   - 实现 `GitLabAdapter`（调用 GitLab REST API `projects/:id` / `repository/files` / `releases`）
2. 修改 `oss_eval.py`：
   - URL 解析支持 `https://gitlab.com/owner/repo` 和 `https://self.host/owner/repo`
   - 通过 `oss_platform.py` 路由到对应 adapter
   - 五维评分逻辑保持不变（GitLab 可能没有 Security Advisories，Risk 维度降级处理）
3. 修改 `oss_analyze.py`：
   - README/CHANGELOG 提取通过 adapter 获取原始文本，后续解析逻辑不变
4. 修改 `oss_compare.py`：
   - 支持混合平台 URL 列表（如同时对比 GitHub 和 GitLab 项目）
5. 更新 `SKILL.md` 和 `prompts/01-evaluate.md`：
   - 脚本速查表增加 `--platform` 参数说明
   - 注明 GitLab 支持及自建实例用法（`--gitlab-url`）

**Constraints**
- 不引入第三方依赖（继续纯标准库 + `urllib.request`）
- GitHub 行为必须保持 100% 向后兼容（现有 96 个测试全部通过）
- GitLab 适配至少覆盖 gitlab.com；自建实例通过 `--gitlab-url` 参数支持
- 新增测试覆盖 `GitLabAdapter` 的 mock 响应（参考现有 `test_oss_analyze.py` 纯函数风格，mock API response）

### Task 2: 本地缓存机制增强

**Why**
当前 `oss_cache.py` 只有基础 TTL。批量评估（`oss_compare.py --from-file`）或 CI 中重复请求同一仓库会浪费 API 配额。

**Plan**
1. 增强 `oss_cache.py`：
   - 增加 `get_with_fallback(key, fetch_fn, ttl=...)` 高阶函数，自动在缓存未命中时调用 fetch_fn 并写入缓存
   - 增加 `prefetch(keys, fetch_fn)` 批量预热
   - 增加 `cache_size_limit`（默认 100MB），超限自动淘汰最旧条目
2. 修改 `oss_eval.py` / `oss_analyze.py` / `oss_compare.py`：
   - 批量模式下优先读取缓存，减少 API 调用
3. 新增测试 `test_oss_cache_advanced.py`：
   - `get_with_fallback` 命中/未命中逻辑
   - size limit 淘汰策略
   - prefetch 批量写入

**Constraints**
- 缓存目录保持 `~/.cache/oss-eval/`
- 淘汰策略用最简单的 LRU（按文件 mtime）
- 不引入 `sqlite3` 或第三方 KV，继续用单个 JSON 文件 per key

### Task 3: 评分算法校准（可选，如时间不足则延后）

**Why**
当前五维权重为固定值（License:15, Activity:25, Community:20, Governance:25, Risk:15）。实际使用中某些维度对特定语言生态权重应不同。

**Plan**
1. 在 `oss_score.py` 中增加 `--preset` 参数：
   - `default`（当前默认值）
   - `enterprise`（提高 Governance + Risk 权重）
   - `startup`（提高 Activity + Community 权重）
2. 更新 `prompts/01-evaluate.md` 说明预设场景

**Constraints**
- 预设权重之和必须为 100
- 增加测试覆盖各预设的归一化

## Validation Checklist

每完成一个 Task：
- [ ] `python -m pytest tests/ -v` 全部通过（现有 96 + 新增测试）
- [ ] `python scripts/oss_eval.py https://github.com/axios/axios --json` 行为不变
- [ ] `python scripts/oss_eval.py https://gitlab.com/gitlab-org/gitlab-runner --json` 新平台可用
- [ ] `python scripts/oss_analyze.py https://github.com/axios/axios --json` 行为不变
- [ ] `python scripts/oss_compare.py --from-file urls.txt --recommend` 支持混合平台 URL
- [ ] `python scripts/oss_cache.py` stats 显示正常
- [ ] SKILL.md / prompts 更新且 UTF-8 无损坏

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
git commit -m "feat: add GitLab platform adapter, enhanced cache, project docs"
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

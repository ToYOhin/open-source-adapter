# open-source-adapter 项目结构索引

> 生成时间：2026-06-18 | 当前测试通过：96/96
> 生成时间：2026-07-02 | 当前测试通过：117/117

## 目录总览

```
open-source-adapter/
├── .github/workflows/oss-audit.yml   # GitHub Actions CI（pytest + smoke test）
├── agents/openai.yaml                # OpenAI agent 配置示例
├── examples/                         # 使用示例
│   ├── cve-scan-python-project.md
│   ├── evaluate-and-integrate-axios.md
│   └── go-redis-adapter.md
├── prompts/                          # 模型 prompt 模板（按意图拆分）
│   ├── 01-evaluate.md                # 评估 / 评分 / 对比
│   ├── 01-evaluate.md                # 评估 / 评分 / 对比（含 GitLab、预设权重）
│   ├── 02-security.md                # 安全审计 / CVE / SBOM
│   ├── 03-analyze.md                 # README/CHANGELOG 分析 / 维护状态
│   ├── 04-integrate.md               # 快速实验 / 适配层生成
│   └── 05-maintain.md                # 版本策略 / 升级监控 / 技术债
├── references/                       # 参考资料
│   ├── integration-patterns.md
│   └── license-cheatsheet.md
├── scripts/                          # 核心脚本（Python 3，纯标准库）
│   ├── oss_eval.py                   # 五维评分 + A-F 等级（支持 GitHub / GitLab）
│   ├── oss_score.py                  # 可定制权重评分 / 批量评估 / 预设场景
│   ├── oss_compare.py                # 多项目并行对比 / 决策矩阵（混合平台）
│   ├── oss_analyze.py                # README/CHANGELOG 提取 + 维护状态
│   ├── oss_security.py               # CVE 扫描 / SBOM / GitHub 安全审计
│   ├── oss_quickstart.py             # 临时目录快速安装 + smoke test
│   ├── oss_integrate.py              # 自动生成适配层模板（ts/js/py/go/rs）
│   ├── oss_platform.py               # 平台抽象层（GitHubAdapter + GitLabAdapter）
│   └── oss_cache.py                  # 本地磁盘缓存（TTL / LRU / prefetch / fallback / stats）
├── tests/                            # pytest 单元测试
│   ├── conftest.py
│   ├── test_oss_eval.py              # 41 tests：评分边界、五维函数、等级边界
│   ├── test_oss_score.py             # 10 tests：权重解析、归一化、JSON 重算
│   ├── test_oss_cache.py             # 13 tests：TTL、clear、stats、损坏容错
│   ├── test_oss_cache_advanced.py    # 8 tests：get_with_fallback、prefetch、LRU 容量淘汰
│   └── test_oss_analyze.py           # 22 tests：README/CHANGELOG 提取纯函数
│   ├── test_oss_analyze.py           # 22 tests：README/CHANGELOG 提取纯函数
│   └── test_oss_platform.py          # 13 tests：URL 解析、adapter 路由、GitLab mock 响应
├── LICENSE
├── README.md
├── SKILL.md                          # 技能入口（薄路由层 ~80 行）
├── NEXT_STAGE_PROMPT.md              # 下一阶段交接 prompt
└── PROJECT_STRUCTURE.md              # 本文件
```

---

## 脚本职责速查

| 脚本 | 核心职责 | 关键入口函数/类 | 典型调用 |
|------|---------|----------------|----------|
| `oss_eval.py` | 拉取 GitHub API 数据，计算 License/Activity/Community/Governance/Risk 五维得分，输出 A-F 等级 | `analyze_repo()`, `calc_grade()`, `ScoreDimension` | `python scripts/oss_eval.py https://github.com/axios/axios --json` |
| `oss_eval.py` | 拉取 GitHub/GitLab API 数据，计算 License/Activity/Community/Governance/Risk 五维得分，输出 A-F 等级 | `analyze_repo()`, `calc_grade()`, `ScoreDimension` | `python scripts/oss_eval.py https://github.com/axios/axios --json` |
| `oss_score.py` | 支持自定义权重重新评分、从 eval JSON 回算、批量评估 | `parse_weights()`, `reweight_from_eval()` | `python scripts/oss_score.py --from-eval eval.json --weights "Activity:30"` |
| `oss_score.py` | 支持自定义权重重新评分、预设场景、从 eval JSON 回算、批量评估 | `parse_weights()`, `reweight_from_eval()` | `python scripts/oss_score.py --from-eval eval.json --preset enterprise` |
| `oss_compare.py` | 多项目并行评估、排名表格、自动推荐最优选项 | `compare()`, `recommend()` | `python scripts/oss_compare.py --from-file urls.txt --recommend` |
| `oss_analyze.py` | 读取 README/CHANGELOG，提取描述、安装命令、版本变更、维护状态 | `analyze()`, `extract_readme_info()`, `extract_changelog_entries()` | `python scripts/oss_analyze.py https://github.com/axios/axios --json` |
| `oss_security.py` | OSV 批量 CVE 查询、GitHub Security 面板、SBOM 生成 | `batch_osv()`, `github_security_audit()`, `generate_sbom()` | `python scripts/oss_security.py batch-osv pypi requests urllib3` |
| `oss_quickstart.py` | 在临时目录安装包并执行 smoke test，支持 6 种包管理器 | `quickstart()`, `smoke_test()` | `python scripts/oss_quickstart.py npm lodash --import-test "console.log(1)"` |
| `oss_integrate.py` | 根据语言生成适配层模板文件 | `generate_adapter()` | `python scripts/oss_integrate.py --language ts --package axios --adapter-name http-client` |
| `oss_platform.py` | 平台抽象层：统一 GitHub / GitLab API 调用，供 eval/analyze/compare 内部使用 | `GitHubAdapter`, `GitLabAdapter`, `create_adapter()` | 内部调用 |
| `oss_cache.py` | 为所有脚本提供本地磁盘缓存，避免重复 GitHub API 调用 | `get()`, `set()`, `clear()`, `stats()` | 被 `oss_eval.py` / `oss_analyze.py` 等内部调用 |
| `oss_cache.py` | 为所有脚本提供本地磁盘缓存，支持 TTL、LRU 容量淘汰、批量预热、fallback 模式 | `get()`, `set()`, `get_with_fallback()`, `prefetch()`, `enforce_size_limit()` | 被 `oss_eval.py` / `oss_analyze.py` 等内部调用 |

---

## 测试覆盖矩阵

| 模块 | 测试文件 | 用例数 | 覆盖要点 |
|------|---------|--------|----------|
| `oss_eval.py` | `test_oss_eval.py` | 16 | `calc_grade` 边界(0/50/60/70/80/90/100)、`score_governance` 边界(全通过/零值/签名比例封顶)、`score_license` 多许可证映射、`score_activity` 活跃度分支、`score_community` 贡献者分布、`score_risk` 风险项扣减 |
| `oss_eval.py` | `test_oss_eval.py` | 41 | `calc_grade` 边界(0/50/60/70/80/90/100)、`score_governance` 边界(全通过/零值/签名比例封顶)、`score_license` 多许可证映射、`score_activity` 活跃度分支、`score_community` 贡献者分布、`score_risk` 风险项扣减 |
| `oss_score.py` | `test_oss_score.py` | 10 | `parse_weights` 空串/单覆盖/多覆盖/全五维/非法键过滤/负值处理/归一化(sum=100)、`reweight_from_eval` 同权重往返/权重变更/缺失维度 |
| `oss_cache.py` | `test_oss_cache.py` | 13 | set/get 往返/覆盖/隔离/多类型、TTL 过期/零值/正常、clear 空与非空、stats 统计、损坏 JSON/缺失 cached_at/非法 cached_at 容错 |
| `oss_cache.py` | `test_oss_cache_advanced.py` | 8 | `get_with_fallback` 命中/未命中/fetch 返回 None、`prefetch` 批量写入/跳过已有、`enforce_size_limit` 未超限保留/LRU 淘汰/空缓存 |
| `oss_analyze.py` | `test_oss_analyze.py` | 22 | `decode_github_content` base64/None/缺字段/非法值、`extract_readme_info` 描述/安装/徽章/贡献指南/行为准则/空文档、`extract_changelog_entries` 标准/无标题/日期括号/v前缀/限制条数/安全项、`determine_maintenance_status` active/slowing/stale/unmaintained/archived/unknown |
| `oss_platform.py` | `test_oss_platform.py` | 13 | `parse_repo_url` GitHub/GitLab.com/自建实例/非法 URL、`create_adapter` 路由到正确 adapter、GitLabAdapter mock 响应（repo_info/commits/releases/file）、`has_security_advisories` 检测、`get_platform_name` |

**运行命令**：`python -m pytest tests/ -v`

---

## Prompt 模板路由

| 用户意图关键词 | 加载文件 | 对应脚本 |
|---------------|---------|---------|
| 评估、评分、对比、靠谱吗、选哪个 | `prompts/01-evaluate.md` | `oss_eval.py` / `oss_score.py` / `oss_compare.py` |
| 安全、CVE、漏洞、SBOM、风险扫描 | `prompts/02-security.md` | `oss_security.py` |
| README、CHANGELOG、维护、文档分析 | `prompts/03-analyze.md` | `oss_analyze.py` |
| 集成、适配、引入、怎么用这个、quickstart | `prompts/04-integrate.md` | `oss_quickstart.py` / `oss_integrate.py` |
| 维护、升级、版本、回退、技术债、锁定 | `prompts/05-maintain.md` | —（策略文档） |

---

## CI/CD 配置

`.github/workflows/oss-audit.yml`
- 触发：`push(master)` + `pull_request`
- Matrix：Python 3.11 / 3.12 / 3.14
- 步骤：安装 pytest → 缓存 `~/.cache/oss-eval` → 运行 96 个单元测试 → smoke test（`oss_eval` / `oss_analyze` 标记 `continue-on-error` 以容忍无 token 时的 rate limit；`oss_security batch-osv` 为硬检查）
步骤：安装 pytest → 缓存 `~/.cache/oss-eval` → 运行 117 个单元测试 → smoke test（`oss_eval` / `oss_analyze` 标记 `continue-on-error` 以容忍无 token 时的 rate limit；`oss_security batch-osv` 为硬检查）

---

## 关键路径

| 路径 | 说明 |
|------|------|
| `H:\codex-output\open-source-adapter-tmp` | Git 仓库工作目录 |
| `C:\Users\HP\.codex\skills\open-source-adapter\` | 本地 skill 镜像目录 |
| `https://github.com/ToYOhin/open-source-adapter` | 远程仓库 |

---
name: open-source-adapter
description: Evaluate, integrate, adapt, and maintain open-source projects in your codebase. Use when the user wants to use a GitHub repo, npm package, Python library, or any third-party open-source project. Triggers include: "怎么用这个项目", "集成开源库", "适配开源代码", "引入第三方库", "评估开源项目", "把开源项目用到我的项目里", "这个库靠谱吗", "要不要用这个项目", "怎么评估第三方库", "依赖安全风险", "替代方案对比", "开源组件治理".
---

# Open Source Adapter

帮助用户高效地把开源项目（GitHub repo、npm 包、Python 库等）集成到自己的开发项目中，并提供持续的维护策略。

## 使用原则

- **先评估，再集成**：不盲目引入，先判断项目质量、活跃度、许可证兼容性、安全健康度。
- **五维评分**：License(15) + Activity(25) + Community(20) + Governance(25) + Risk(15) = 100 分，输出 A-F 等级。
- **最小依赖**：优先用现成包管理器安装，避免手动拷贝代码或 git submodule，除非有特殊原因。
- **隔离适配层**：在业务代码和开源库之间加一层薄 wrapper/adapter，方便未来替换或升级。
- **验证优先**：集成后必须跑通最小验证（测试、demo、类型检查）。
- **安全审计**：引入前检查已知 CVE、传递依赖风险、二进制产物来源。
- **记录技术债**：每一个引入的库都要记录"为什么引入"和"预期替代方案"。

## 意图路由

根据用户意图加载对应的详细 prompt 模板：

| 用户意图 | 加载 prompt | 关键词 |
|----------|-------------|--------|
| 评估项目质量、评分、对比 | `prompts/01-evaluate.md` | 评估、评分、对比、靠谱吗、选哪个 |
| 安全审计、CVE、SBOM | `prompts/02-security.md` | 安全、CVE、漏洞、SBOM、风险扫描 |
| 分析 README/CHANGELOG、维护状态 | `prompts/03-analyze.md` | README、CHANGELOG、维护、文档分析 |
| 快速实验、生成适配层、集成方案 | `prompts/04-integrate.md` | 集成、适配、引入、怎么用这个、quickstart |
| 版本策略、升级监控、回退、技术债 | `prompts/05-maintain.md` | 维护、升级、版本、回退、技术债、锁定 |

## 辅助脚本速查

| 脚本 | 用途 | 关键参数 |
|---|---|---|
| `oss_eval.py <url>` | 五维评分 + A-F 等级（支持 GitHub / GitLab / 自建 GitLab） | `--json`, `--token`, `--output`, `--no-cache`, `--clear-cache`, `--gitlab-url` |
| `oss_score.py <url>` | 可定制权重评分，含预设场景 | `--weights`, `--preset`, `--batch`, `--from-eval`, `--no-cache` |
| `oss_compare.py <urls...>` | 多项目对比 + 推荐 | `--from-file`, `--recommend`, `--json`, `--no-cache` |
| `oss_analyze.py <url>` | README/CHANGELOG 提取 + 维护状态 | `--json`, `--token`, `--no-cache` |
| `oss_security.py github <repo>` | GitHub 安全 posture 审计 | `--token` |
| `oss_security.py pypi/npm <pkg>` | CVE 漏洞查询 | `--version` |
| `oss_security.py batch-osv <eco> <pkgs...>` | 批量 OSV 查询 | — |
| `oss_security.py sbom <path>` | 最小 SBOM 生成 | `--pm pip/npm/pnpm/yarn/cargo/uv` |
| `oss_quickstart.py <pm> <pkg>` | 临时目录快速安装 + smoke test | `--import-test`, `--timeout`, `--no-venv` |
| `oss_integrate.py` | 自动生成适配层模板 | `--language`, `--package`, `--adapter-name` |
| `oss_platform.py` | 平台抽象层（GitHubAdapter / GitLabAdapter），被 eval/analyze/compare 内部调用 | — |
| `oss_cache.py` | 本地磁盘缓存（TTL / LRU 容量淘汰 / 批量预热 / stats / 容错） | `get_with_fallback()`, `prefetch()`, `enforce_size_limit()` |

## 单元测试

运行全部测试：
```bash
python -m pytest tests/ -v
```

测试覆盖：
- **test_oss_eval.py**: calc_grade 边界、五维评分各函数边界条件
- **test_oss_score.py**: parse_weights 归一化、reweight_from_eval JSON 重算
- **test_oss_cache.py**: TTL 过期、clear/stats、损坏文件容错
- **test_oss_analyze.py**: README/CHANGELOG 提取纯函数（无 API 依赖）
- **test_oss_cache_advanced.py**: get_with_fallback、prefetch、LRU 容量淘汰（8 tests）
- **test_oss_platform.py**: URL 解析、GitHub/GitLab adapter 创建、GitLabAdapter mock 响应（13 tests）

## 参考资料

- **集成模式库**：`references/integration-patterns.md`
- **许可证速查**：`references/license-cheatsheet.md`

## 禁止事项

- 不经评估直接集成。
- 不经安全审计直接引入生产环境。
- 把开源项目源码直接复制到业务目录而不记录来源和版本。
- 忽略许可证，特别是 GPL 系列。
- 不做适配层，让业务代码直接依赖第三方库的具体接口。
- 不记录技术债，导致"为什么引入这个库"成为未解之谜。
- 不监控版本更新，让已知 CVE 在代码库中长期存在。

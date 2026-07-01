# open-source-adapter 项目审查与精简报告

## 当前结构概览

| 模块 | 文件 | 职责 | 行数 |
|------|------|------|------|
| 评估核心 | `oss_eval.py` | 五维评分、API 调用、CLI 入口 | 716 |
| 权重引擎 | `oss_score.py` | 自定义权重、批量评估、预设 | 401 |
| 对比工具 | `oss_compare.py` | 多项目对比、推荐 | 302 |
| 安全审计 | `oss_security.py` | CVE/OSV、SBOM、GitHub Security | 527 |
| 源码分析 | `oss_analyze.py` | README/CHANGELOG 提取 | 419 |
| 集成检查 | `oss_integrate.py` | CI、依赖、集成适配 | 560 |
| 平台抽象 | `oss_platform.py` | GitHub/GitLab 适配器、Token 解析 | 404 |
| 缓存/离线 | `oss_cache.py` | 本地缓存、LRU、离线模式 | 171 |
| 快速向导 | `oss_quickstart.py` | 本地冒烟测试向导 | 175 |
| 公共工具 | `oss_common.py` | 通用 CLI 参数、JSON 输出、文件写入 | 35 |
| Prompts | `prompts/*.md` | 5 个场景模板 | ~308 |
| 测试 | `tests/*.py` | 8 个测试文件 + conftest | ~1054 |

**总代码行数**：约 3710 行（脚本）+ 1054 行（测试）+ 308 行（Prompt）

---

## 已实施的精简（本次修改）

1. **提取公共 CLI 模块 `oss_common.py`**
   - 统一 `add_common_args(parser)`：整合 `--token`、`--json`、`--no-cache`、`--offline`、`--verbose`、`--gitlab-url`、`--output`、`--clear-cache` 等通用参数
   - 统一 `write_output(text, path)`：消除 `print(output)` + `if args.output: open(...)` 的重复模式
   - 统一 `dump_json(data)`：封装 `json.dumps(..., ensure_ascii=False, indent=2)`
   - 受益脚本：`oss_eval.py`（-17 行）、`oss_score.py`（-8 行）、`oss_compare.py`（-4 行）

2. **删除死代码**
   - 移除 `oss_eval.py` 中已弃用的 `parse_github_url()`（`oss_platform.parse_repo_url` 已取代之）
   - 修复 `oss_analyze.py`、`oss_score.py` 的导入链，不再依赖 `oss_eval.parse_github_url`

3. **修复编码问题**
   - 移除 `oss_quickstart.py` 的 UTF-8 BOM 前缀，确保 AST 解析和跨编辑器兼容

---

## 剩余不足与优化空间

### 不足 1：双轨 API 调用并存
`oss_eval.py` 内部仍保留 `github_api()` 函数（直接调用 `urllib.request`），而 `oss_platform.py` 已提供 `GitHubAdapter`/`GitLabAdapter` 抽象层。两套机制并存增加了维护成本。理想状态是让 `oss_eval.py` 的评分逻辑完全通过 `adapter` 获取数据，逐步淘汰 `github_api()`。

### 不足 2：`oss_eval.py` 职责过重
716 行的 `oss_eval.py` 同时承担：数据获取、五维评分、结果渲染、CLI 入口。未来可考虑将 `score_*` 函数拆分为独立 `oss_scoring.py` 模块，让 `oss_eval.py` 专注于编排和 CLI。

### 不足 3：缺少统一 CLI 入口
当前有 6 个独立的 `main()` 函数（`oss_eval`、`oss_score`、`oss_compare`、`oss_analyze`、`oss_security`、`oss_integrate`）。每个都重复实现类似的参数解析和输出逻辑。若新增功能，开发者需复制粘贴 argparse 样板。建议未来引入子命令模式（如 `python -m oss_adapter eval <url>`），进一步减少入口文件数量。

### 不足 4：测试覆盖率在边界场景有缺口
现有 126 个测试覆盖了核心评分、缓存、平台适配器、Token 解析，但缺少：
- 大规模批量评估的性能/内存测试
- 无网络环境下的端到端离线流程测试
- GitLab 自建实例的 Token 失效/重试测试

### 不足 5：Prompt 模板与评分维度未对齐
`prompts/01-evaluate.md` 等 5 个模板主要面向人工决策流程，尚未与 `oss_eval.py` 的五维评分输出直接对接。若要让 LLM Agent 直接消费评分 JSON，需要在 Prompt 中增加“输入格式说明”和“维度权重解释”。

---

## 高效运用建议（减少 Token/API 消耗）

### API Token 层面
1. **优先使用 `--offline` 模式复评**：对已评估过的仓库，第二次评估直接用缓存，零 API 调用。
2. **批量评估前预热缓存**：运行 `python scripts/oss_compare.py --from-file urls.txt` 前，先用 `oss_eval.py` 逐个跑一遍并启用缓存，后续批量对比完全走本地。
3. **共用 Token 与环境变量**：将 `GITHUB_TOKEN` 和 `GITLAB_TOKEN` 写入系统环境变量，避免在命令行中反复传递 `--token`，降低泄露风险。

### LLM Context 层面
1. **按需加载脚本**：`SKILL.md` 作为薄路由层，不要一次性把全部 9 个脚本喂给 LLM。根据任务只引用对应脚本（评估用 `oss_eval.py`，对比用 `oss_compare.py`）。
2. **使用 `--json` 输出替代 Markdown**：JSON 更紧凑，且不含装饰性文本，能减少后续处理时的上下文长度。
3. **活用 `oss_score.py --preset`**：对同类仓库使用相同预设（`default`/`enterprise`/`startup`），避免每次重写 `--weights` 长字符串。

---

## 下一阶段（Stage 8）可选方向

1. **TUI / 交互式评估**：基于 `rich` 或 `curses` 提供交互式仓库评估向导（需确认是否引入第三方依赖）。
2. **报告导出**：支持生成 `.html`/`.pdf` 格式的评估报告，便于归档和分享。
3. **更多平台适配**：扩展 `oss_platform.py` 支持 Gitee、Bitbucket 等国内/海外平台。
4. **统一 CLI 入口**：将 6 个独立入口合并为 `oss_cli.py` 子命令体系。
5. **评分维度插件化**：让 `score_*` 函数支持外部插件注册，用户可自定义维度。

---

*本报告基于 commit `02a8d60` 生成，精简修改已通过 126 个单元测试验证。*

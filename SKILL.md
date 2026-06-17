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

## 核心流程

### 1. 项目评估（5 分钟决策）

运行 `oss_eval.py <github-url>` 自动获取五维评分：

```bash
python oss_eval.py https://github.com/axios/axios
python oss_eval.py https://github.com/axios/axios --json --output eval.json
```

支持本地缓存（24h TTL）避免重复 API 调用：
```bash
python oss_eval.py https://github.com/axios/axios --no-cache   # 强制刷新
python oss_eval.py https://github.com/axios/axios --clear-cache  # 清空缓存
```

**评分维度**：

| 维度 | 权重 | 说明 |
|------|------|------|
| License | 15% | MIT/Apache-2.0/BSD 满分；GPL 系列降分；NOASSERTION 需人工审核 |
| Activity | 25% | 最近 commit 时间、release 频率 (12mo)、issue 健康度 |
| Community | 20% | Stars、Forks、贡献者数量（bus factor 风险） |
| Governance | 25% | SECURITY.md、CI/SAST、Branch Protection、PR Review、依赖更新工具、签名提交 |
| Risk | 15% | 是否归档、二进制产物、许可证未检测、长期无更新 |

**输出**：总分 (0-100)、A-F 等级、各维度明细、 concerns、recommendations。

Red flag 自动提醒：GPL 许可证、长期未维护、无安全策略、单贡献者、二进制产物未签名。

### 2. 可定制权重评分

运行 `oss_score.py` 调整维度权重或批量评估：

```bash
# 从已有 eval JSON 重新评分（强调社区维度）
python oss_score.py --from-eval eval.json --weights "Community:30,Activity:20"

# 独立评估并调整权重
python oss_score.py https://github.com/axios/axios --weights "License:20,Risk:25"

# 批量评估（从文件读取 URL）
python oss_score.py --batch urls.txt --output scores.md
```

### 3. 多项目对比

运行 `oss_compare.py` 并行评估多个候选库，自动生成对比表格和推荐：

```bash
# 命令行直接对比
python oss_compare.py https://github.com/axios/axios https://github.com/sindresorhus/got --output compare.md

# 从文件批量对比
python oss_compare.py --from-file urls.txt --recommend --top 3 --output compare.md

# JSON 输出（便于 CI/CD 集成）
python oss_compare.py --from-file urls.txt --json --output compare.json
```

**对比输出**：排名表格、决策矩阵、最佳维度标注、避免建议、替代推荐。

### 4. 自动文档分析（README / CHANGELOG 提取）

运行 `oss_analyze.py` 自动提取项目 README 和 CHANGELOG 中的关键信息：

```bash
python oss_analyze.py https://github.com/axios/axios
python oss_analyze.py https://github.com/axios/axios --json
```

**提取内容**：
- **README**: 项目描述、安装命令、使用示例、徽章、是否包含 CONTRIBUTING/Code of Conduct
- **CHANGELOG**: 最近版本变更、Breaking Changes、弃用信息、安全修复
- **维护状态**: active / slowing / stale / unmaintained / archived

**输出**：Markdown 或 JSON，包含推荐行动（如"Safe to adopt"、"Avoid for new projects"）。

### 5. 安全审计（引入前必做）

运行 `oss_security.py` v2 进行多层审计：

**CVE 漏洞扫描**（支持批量）：
```bash
python oss_security.py pypi requests --version 2.31.0
python oss_security.py npm lodash

# 批量查询（ polite delay 自动间隔）
python oss_security.py batch-osv pypi requests urllib3 certifi flask
```
查询 OSV (Open Source Vulnerabilities) 数据库，返回已知 CVE 及其严重程度（CRITICAL/HIGH/MEDIUM/LOW）。

**GitHub 仓库安全 posture**：
```bash
python oss_security.py github axios/axios --token ghp_xxx
```
检查 SECURITY.md、CI 工作流、SAST、Branch Protection、PR Review、依赖更新工具、签名提交、release 签名、贡献者数量、二进制产物。

**SBOM 与依赖深度**：
```bash
python oss_security.py sbom . --pm npm
python oss_security.py sbom . --pm pnpm
python oss_security.py sbom . --pm pip
python oss_security.py sbom . --pm uv
python oss_security.py sbom . --pm cargo
```
生成最小软件物料清单，统计传递依赖数量。超过 50 个传递依赖时额外提醒供应链攻击面。

**安全红线**：
- 已知高危 CVE 未修复：禁止引入，除非有官方补丁或明确缓解措施
- Release 包含未签名二进制：生产环境使用需谨慎，优先从源码构建
- 无 SECURITY.md：发现漏洞时无披露渠道，风险自担
- 单贡献者：bus factor 风险高，评估内部维护能力

### 5. 快速实验（本地跑通）

在临时目录中跑通该项目的 Quick Start：

```bash
python oss_quickstart.py npm <package> --import-test "..."
python oss_quickstart.py pnpm <package> --import-test "..."
python oss_quickstart.py pip <package> --import-test "..." --no-venv
python oss_quickstart.py uv <package> --import-test "..."
python oss_quickstart.py cargo <crate>
```

Windows 兼容性说明：
- pip 场景默认创建 venv，如果超时可用 `--no-venv` 跳过
- 所有场景支持 `--timeout` 参数控制超时
- npm/pnpm/yarn/uv 自动识别 Windows 的 `.cmd`/`.exe` 后缀

实验通过标准：
- 安装无报错
- Quick Start / demo 能跑通
- 核心 API 调用成功
- 无严重的类型错误或运行时警告

### 6. 集成方案选择

| 场景 | 推荐方式 | 说明 |
|---|---|---|
| npm/JS 库 | `npm install` / `pnpm add` | 优先用包管理器，版本锁定 |
| Python 库 | `pip install` / `uv add` | 写入 `requirements.txt` / `pyproject.toml` |
| Go 模块 | `go get` | 直接引入 module |
| Rust crate | `cargo add` | 写入 `Cargo.toml` |
| 必须改源码 | `fork` 或 `patch-package` | 记录改动，方便后续同步 |
| 无包管理器 | `git submodule` 或 vendored copy | 最后手段，需记录版本和来源 |

**禁忌**：不要把整个开源项目源码直接复制粘贴到业务代码目录中，除非它是一个极小的单文件工具。

### 7. 自动生成适配层

运行 `oss_integrate.py` 自动生成适配层模板：

```bash
python oss_integrate.py --project . --language ts --package axios --adapter-name http-client
python oss_integrate.py --project . --language py --package requests --adapter-name http-client
python oss_integrate.py --project . --language go --package net/http --adapter-name http-client
```

生成的文件：
- `src/adapters/<adapter-name>.ts`  -  -  接口定义 + 封装实现 + 错误转换
- `src/adapters/<adapter-name>_test.ts`  -  -  最小测试模板

适配层职责：
- 封装核心调用，暴露项目需要的接口
- 统一错误处理，将库的错误转换为自己的错误类型
- 配置收敛：把该库的所有配置项集中在适配层初始化中
- 版本隔离：如果未来需要替换库，只需修改适配层

### 8. 集成验证

集成后必须执行的验证：

1. **类型检查**：`tsc --noEmit` / `mypy` / `cargo check`
2. **安装验证**：删除 `node_modules` / `.venv` 后重新安装，确认依赖恢复
3. **测试覆盖**：运行适配层的测试，验证接口能正常工作
4. **构建验证**：如果项目有构建步骤，确认集成后构建仍能通过

## 维护策略（引入后）

### 版本锁定策略

**什么时候 pin 精确版本**：
- 核心基础设施库（数据库驱动、HTTP 客户端、序列化库）
- 曾经发生过 breaking change 的库
- 安全敏感库（加密、认证）

**什么时候用 semver range**：
- 工具类库（lodash、date-fns）
- 有良好 CHANGELOG 和 release note 的成熟项目
- 团队有自动化测试覆盖的领域

**具体做法**：
```toml
# Python (pyproject.toml)
dependencies = [
    "requests>=2.31.0,<3.0.0",  # semver range
    "cryptography==42.0.0",      # pinned
]
```

```json
// Node.js (package.json)
"dependencies": {
    "axios": "^1.6.0",    // semver range
    "bcrypt": "5.1.1"     // pinned
}
```

### 升级监控

**Dependabot 配置模板**（`.github/dependabot.yml`）：
```yaml
version: 2
updates:
  - package-ecosystem: "npm"
    directory: "/"
    schedule:
      interval: "weekly"
    open-pull-requests-limit: 5
    labels:
      - "dependencies"
```

**Renovate 配置模板**（`renovate.json`）：
```json
{
  "extends": ["config:base"],
  "schedule": ["before 9am on monday"],
  "packageRules": [
    {
      "matchUpdateTypes": ["minor", "patch"],
      "automerge": true
    }
  ]
}
```

**升级检查清单**：
- [ ] 阅读 CHANGELOG / release notes
- [ ] 在 staging 环境跑完全量测试
- [ ] 检查是否有 breaking change 影响适配层
- [ ] 确认没有新的传递依赖引入

### 回退预案

**Feature Flag 降级**：
如果新引入的库导致生产问题，业务代码应能通过配置开关快速回退：

```typescript
const config = {
  useNewCache: process.env.USE_NEW_CACHE === "true",
};
const cache = config.useNewCache ? new RedisCache() : new InMemoryCache();
```

**版本回退命令**：
```bash
# npm
npm install <package>@<previous-version>

# pip
pip install "<package>==<previous-version>"

# cargo
cargo update -p <crate> --precise <version>
```

### 技术债记录

在项目中维护一个 `TECH_DEBT.md` 或 `ADOPTED_LIBS.md`：

```markdown
## 已引入的第三方库

### axios (HTTP 客户端)
- **引入日期**: 2024-06-01
- **引入原因**: 项目需要统一的 HTTP 请求层，支持拦截器和自动重试
- **评估结果**: MIT 许可证，109K stars，活跃维护，无已知高危 CVE
- **适配层**: `src/adapters/http-client.ts`
- **版本策略**: pinned to 1.6.0 (核心基础设施)
- **预期替代方案**: 未来可能替换为 fetch + 自研中间件
- **维护责任人**: @username
- **下次 review 日期**: 2025-06-01
```

## 辅助脚本速查

| 脚本 | 用途 | 关键参数 |
|---|---|---|
| `oss_eval.py <url>` | 五维评分 + A-F 等级 | `--json`, `--token`, `--output`, `--no-cache`, `--clear-cache` |
| `oss_score.py <url>` | 可定制权重评分 | `--weights`, `--batch`, `--from-eval`, `--no-cache` |
| `oss_compare.py <urls...>` | 多项目对比 + 推荐 | `--from-file`, `--recommend`, `--json`, `--no-cache` |
| `oss_analyze.py <url>` | README/CHANGELOG 自动提取 + 维护状态评估 | `--json`, `--token`, `--no-cache` |
| `oss_security.py github <repo>` | GitHub 安全 posture 审计 | `--token` |
| `oss_security.py pypi/npm <pkg>` | CVE 漏洞查询 | `--version` |
| `oss_security.py batch-osv <eco> <pkgs...>` | 批量 OSV 查询 |  -  |
| `oss_security.py sbom <path>` | 最小 SBOM 生成 | `--pm pip/npm/pnpm/yarn/cargo/uv` |
| `oss_quickstart.py <pm> <pkg>` | 临时目录快速安装 + smoke test | `--import-test`, `--timeout`, `--no-venv` |
| `oss_integrate.py` | 自动生成适配层模板 | `--language`, `--package`, `--adapter-name` |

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

## 参考资料

- **集成模式库**：`references/integration-patterns.md`  -  -  不同语言/框架的具体集成示例
- **许可证速查**：`references/license-cheatsheet.md`  -  -  常见开源许可证兼容性速查
- **安全审计指南**：`references/security-checklist.md`  -  -  供应链安全审计详细 checklist

## 禁止事项

- 不经评估直接集成。
- 不经安全审计直接引入生产环境。
- 把开源项目源码直接复制到业务目录而不记录来源和版本。
- 忽略许可证，特别是 GPL 系列。
- 不做适配层，让业务代码直接依赖第三方库的具体接口。
- 不记录技术债，导致"为什么引入这个库"成为未解之谜。
- 不监控版本更新，让已知 CVE 在代码库中长期存在。

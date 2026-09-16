# Open Source Adapter

[English](#english) | [简体中文](#简体中文)

项目结构与两张流程图见 [architecture.md](docs/architecture.md)；相关开源工具和 GPT 方法对比见 [comparison.md](docs/comparison.md)。新的 [输出契约](docs/output-contract.md) 说明摘要、安静落盘、未知状态和退出码。安装实验的临时目录不是系统沙箱；pip 隔离失败会停止，模板默认不会覆盖已有文件。

## English

Open Source Adapter is a Codex skill and a Python command-line toolkit for making evidence-based open-source adoption decisions. It helps teams evaluate a repository before integration, compare alternatives, inspect maintenance and security signals, validate a package in isolation, and generate a thin adapter boundary for application code.

Runtime code uses only the Python standard library. `pytest` is required only for running the test suite.

### What It Provides

| Capability | Outcome |
| --- | --- |
| Repository evaluation | A five-dimension assessment of license, activity, community, governance, and risk, with an A-F grade. |
| Candidate comparison | Ranked Markdown, JSON, or CSV output for multiple repositories. |
| Maintenance analysis | README, CHANGELOG, release, and maintenance signals in a machine-readable report. |
| Security utilities | OSV lookups, GitHub security-posture checks, and lightweight SBOM generation. |
| Package validation | A temporary installation and smoke-test workflow. |
| Integration scaffolding | Adapter templates for TypeScript, JavaScript, Python, Go, and Rust. |

### Requirements

- Python 3.11 or later.
- Network access for live repository metadata and OSV queries.
- `pytest` only when running tests.
- A GitHub token may improve access to private or permission-gated GitHub security signals; never commit tokens or place them in reports.

### Get Started

```powershell
git clone https://github.com/ToYOhin/open-source-adapter.git
cd open-source-adapter
python scripts\oss_cli.py --help
python -m pytest tests/ -q
```

Use `scripts\oss_cli.py` as the unified interface. Direct entrypoints such as `scripts\oss_eval.py`, `scripts\oss_compare.py`, and `scripts\oss_security.py` remain supported for existing automation.

### Typical Adoption Workflow

1. Evaluate a repository before adding it to a project.

   ```powershell
   python scripts\oss_cli.py eval https://github.com/psf/requests --json --output eval.json
   ```

2. Compare credible alternatives and keep the result in a review-friendly format.

   ```powershell
   python scripts\oss_cli.py compare https://github.com/psf/requests https://github.com/encode/httpx --format csv --output compare.csv
   ```

3. Review maintenance and security signals.

   ```powershell
   python scripts\oss_cli.py analyze https://github.com/psf/requests --json --output analyze.json
   python scripts\oss_cli.py security batch-osv PyPI requests idna
   python scripts\oss_cli.py security sbom . --pm pip
   ```

4. Prove the smallest useful installation path before integration.

   ```powershell
   python scripts\oss_cli.py quickstart pip idna --import-test "import idna; print(idna.encode('example.com').decode())"
   ```

5. Generate an adapter template, then tailor it and its tests to the host application.

   ```powershell
   python scripts\oss_cli.py integrate --project . --language py --package requests --adapter-name http-client
   ```

`--language` accepts `py`, `ts`, `js`, `go`, and `rs`.

### Output And Decision Boundaries

- Use `--json` for downstream programs and `--format csv` for spreadsheets or review workflows.
- Repository metadata, release state, and vulnerability data change over time. Re-run live commands before an adoption or release decision.
- An assessment is a decision aid, not a security certification, legal opinion, or substitute for project-specific testing.
- `batch-osv` queries package names by default. It is not a complete, version-pinned vulnerability conclusion.
- `security sbom . --pm pip` prefers the target directory's `requirements.txt` when present.

### Use As A Local Codex Skill

From a checked-out repository, copy the tracked project files to the local skill directory:

```powershell
$destination = "$env:USERPROFILE\.codex\skills\open-source-adapter"
New-Item -ItemType Directory -Force $destination
Copy-Item -Recurse -Force .\* $destination
```

The included `SKILL.md` routes evaluation, security, analysis, integration, and maintenance requests to the relevant workflow prompts.

### Contributing, Security, And License

- Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.
- Report suspected vulnerabilities privately as described in [SECURITY.md](SECURITY.md); do not open a public issue for a security report.
- See the [public roadmap](docs/roadmap.md) for planned work.
- This project is available under the [MIT License](LICENSE).

## 简体中文

Open Source Adapter 是一个 Codex skill 和 Python 命令行工具，用于在引入开源依赖前形成有证据、可复核的判断。它覆盖仓库评估、候选项目比较、维护与安全信号检查、隔离安装验证，以及为业务代码生成轻量适配器边界。

运行时代码仅使用 Python 标准库。只有执行测试时才需要安装 `pytest`。

### 核心能力

| 能力 | 产出 |
| --- | --- |
| 仓库评估 | 从许可证、活跃度、社区、治理和风险五个维度给出 A-F 等级。 |
| 候选比较 | 对多个仓库生成排序后的 Markdown、JSON 或 CSV 结果。 |
| 维护分析 | 提取 README、CHANGELOG、发布记录和维护状态信号，并可输出机器可读报告。 |
| 安全工具 | 查询 OSV、检查 GitHub 安全态势、生成轻量 SBOM。 |
| 包验证 | 在临时环境中安装包并执行最小冒烟测试。 |
| 接入模板 | 为 TypeScript、JavaScript、Python、Go、Rust 生成适配器模板。 |

### 环境要求

- Python 3.11 或更高版本。
- 查询实时仓库元数据和 OSV 时需要网络连接。
- 仅运行测试时需要 `pytest`。
- GitHub token 可以改善私有仓库或受权限限制的安全信号获取；不要把 token 提交到仓库或写入报告。

### 快速开始

```powershell
git clone https://github.com/ToYOhin/open-source-adapter.git
cd open-source-adapter
python scripts\oss_cli.py --help
python -m pytest tests/ -q
```

推荐使用统一入口 `scripts\oss_cli.py`。为兼容已有自动化，`scripts\oss_eval.py`、`scripts\oss_compare.py`、`scripts\oss_security.py` 等直接入口仍可使用。

### 推荐采用流程

1. 在把依赖加入项目之前，先评估仓库。

   ```powershell
   python scripts\oss_cli.py eval https://github.com/psf/requests --json --output eval.json
   ```

2. 比较可信候选项，并保存便于评审的结果。

   ```powershell
   python scripts\oss_cli.py compare https://github.com/psf/requests https://github.com/encode/httpx --format csv --output compare.csv
   ```

3. 检查维护和安全信号。

   ```powershell
   python scripts\oss_cli.py analyze https://github.com/psf/requests --json --output analyze.json
   python scripts\oss_cli.py security batch-osv PyPI requests idna
   python scripts\oss_cli.py security sbom . --pm pip
   ```

4. 在真正集成前，验证最小可用的安装路径。

   ```powershell
   python scripts\oss_cli.py quickstart pip idna --import-test "import idna; print(idna.encode('example.com').decode())"
   ```

5. 生成适配器模板，并结合目标项目的接口和测试规范完成调整。

   ```powershell
   python scripts\oss_cli.py integrate --project . --language py --package requests --adapter-name http-client
   ```

`--language` 使用短代码：`py`、`ts`、`js`、`go`、`rs`。

### 输出与使用边界

- 下游程序使用 `--json`；表格、评审和人工比较使用 `--format csv`。
- 仓库元数据、发布状态和漏洞信息会持续变化。做采纳或发布决策前应重新执行实时查询。
- 评估结果用于辅助决策，不构成安全认证、法律意见，也不能代替针对项目本身的测试。
- `batch-osv` 默认以包名查询，不是针对精确安装版本的完整漏洞结论。
- `security sbom . --pm pip` 在目标目录中存在 `requirements.txt` 时会优先读取它。

### 安装为本地 Codex Skill

在已克隆的仓库目录中，将项目文件复制到本机 skill 目录：

```powershell
$destination = "$env:USERPROFILE\.codex\skills\open-source-adapter"
New-Item -ItemType Directory -Force $destination
Copy-Item -Recurse -Force .\* $destination
```

仓库内的 `SKILL.md` 会将评估、安全、分析、接入和维护类请求路由到对应的工作流提示。

### 贡献、安全与许可证

- 提交 Pull Request 前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。
- 怀疑存在安全问题时，请按 [SECURITY.md](SECURITY.md) 私下报告，不要公开创建安全问题。
- 后续计划见 [公开路线图](docs/roadmap.md)。
- 本项目采用 [MIT License](LICENSE)。

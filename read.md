# Open Source Adapter 中文指南

Open Source Adapter 是一个 Codex skill 和纯 Python 标准库命令行工具，用来在采用开源依赖之前完成可复核的评估、比较、安全检查和接入验证。

它不替代专业安全扫描器或人工法律判断。它的作用是把“这个依赖能不能用”的初步决策整理成一套可重复执行的流程。

## 适用场景

- 在多个 GitHub 或 GitLab 项目之间选择依赖。
- 检查许可证、维护活跃度、社区、治理和已知风险。
- 导出 JSON 或 CSV，交给脚本、表格或评审流程继续处理。
- 查询 OSV 漏洞、生成轻量 SBOM，或检查 GitHub 安全设置。
- 在临时环境中安装并冒烟验证一个包。
- 为第三方库生成一层适配器模板，降低业务代码与外部 API 的耦合。

## 前提

- Python 3.11 或更高版本。
- 运行实时仓库评估和漏洞查询时需要网络连接。
- 运行测试时需要安装 `pytest`；运行 CLI 本身不需要第三方运行时依赖。

## 获取与验证

```powershell
git clone https://github.com/ToYOhin/open-source-adapter.git
cd open-source-adapter
python -m pytest tests/ -q
python scripts\oss_cli.py --help
```

默认使用统一入口 `scripts\oss_cli.py`。原有的 `scripts\oss_eval.py`、`scripts\oss_compare.py` 等直接入口仍保持兼容。

## 常用命令

### 评估单个项目

```powershell
python scripts\oss_cli.py eval https://github.com/psf/requests --json --output eval.json
```

结果包含许可证、活跃度、社区、治理、风险五个维度，以及 A 到 F 的综合等级。分数和仓库数据会随时间变化，做最终采纳决策前应重新运行。

### 使用不同权重评分

```powershell
python scripts\oss_cli.py score https://github.com/psf/requests --preset enterprise --json
```

内置预设为 `default`、`enterprise` 和 `startup`。也可以使用 `--weights` 调整单项权重。

### 比较候选项目并导出 CSV

```powershell
python scripts\oss_cli.py compare https://github.com/psf/requests https://github.com/encode/httpx --format csv --output compare.csv
```

CSV 适合在 Excel 或其他表格工具中查看；JSON 适合交给程序继续处理。

### 分析维护信号

```powershell
python scripts\oss_cli.py analyze https://github.com/psf/requests --json --output analyze.json
```

该命令提取 README、CHANGELOG 和版本发布等信号，用于辅助判断项目是否仍在积极维护。

### 查询漏洞与生成 SBOM

```powershell
python scripts\oss_cli.py security batch-osv PyPI requests idna
python scripts\oss_cli.py security sbom . --pm pip
```

`batch-osv` 默认按包名查询，不等同于针对精确安装版本的完整风险结论。`sbom --pm pip` 会优先读取目标目录的 `requirements.txt`。

### 临时安装并冒烟验证

```powershell
python scripts\oss_cli.py quickstart pip idna --import-test "import idna; print(idna.encode('example.com').decode())"
```

命令会在临时目录中操作；安装来自包管理器，请只对可信包执行。

### 生成适配器模板

```powershell
python scripts\oss_cli.py integrate --project . --language py --package requests --adapter-name http-client
```

`--language` 使用短代码：`py`、`ts`、`js`、`go` 或 `rs`。生成结果是模板，需按目标项目的接口和测试规范调整后再使用。

## 安装为本地 Codex Skill

将克隆出的仓库目录复制到 Codex 的 skill 目录：

```powershell
$destination = "$env:USERPROFILE\.codex\skills\open-source-adapter"
New-Item -ItemType Directory -Force $destination
Copy-Item -Recurse -Force .\* $destination
```

之后在 Codex 中提出开源项目评估、依赖安全检查、SBOM、比较或适配器接入等任务时，`SKILL.md` 会提供对应流程。

## 反馈与安全问题

- 一般问题和功能建议请使用 GitHub Issues。
- 安全问题请不要公开提交；请按 [SECURITY.md](SECURITY.md) 的方式私下报告。
- 欢迎提交小而聚焦的改动；提交前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 许可证

本项目采用 [MIT License](LICENSE)。

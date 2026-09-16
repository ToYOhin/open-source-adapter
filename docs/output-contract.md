# 报告与失败契约

## 保存完整证据，缩短对话输出

```powershell
python -B scripts/oss_cli.py eval https://github.com/ToYOhin/open-source-adapter --summary --output eval.json
python -B scripts/oss_cli.py score --from-eval eval.json --preset enterprise --summary
python -B scripts/oss_cli.py analyze https://github.com/ToYOhin/open-source-adapter --json --quiet --output analyze.json
```

`eval` / `score --summary` 输出紧凑 JSON：`url`、`total_score`、`grade`、`concerns`、`recommendations`、`evidence`。它保留风险和来源方式，不带完整维度与原始元数据；同时给 `--output` 时，文件保存完整 JSON，可供后续重评分。摘要文件不能代替完整重评分输入。

`eval`、`score`、`compare`、`analyze` 支持 `--quiet --output`。该选项抑制报告 stdout，不隐藏 stderr 或失败退出码；不能与 `--summary` 同用。默认输出行为仍保留。

`evidence.evaluated_at` 是评估执行时间，不代表所有缓存事实都刚更新。`offline` 和 `cache_enabled` 描述采集方式；重新加权保留旧证据并增加 `reweighted_at` 和 `repository_data_refreshed: false`，不把重算当成重新调查。

## 不完整的仓库批次

`compare` 失败时保留已成功的仓库及失败 URL，并退出 `1`。JSON 含 `status: ok|partial|error` 与 `errors`；CSV 用空分数、`UNKNOWN` 等级及错误说明表示失败行；Markdown 列出失败项。

`score --batch` 成功时完整 JSON 保留既有列表格式。不完整批次退出 `1`，完整 JSON 改为 `{status, results, errors}`，其中 `results` 保存成功的完整报告；Markdown 同样保留失败项。新的批量 `--summary` 始终使用 `{status, results, errors}`，每个成功结果为摘要。

先检查退出码，再消费文件。命令在参数或初始化阶段失败时，路径上可能仍有旧文件。

## OSV 查询

```powershell
python -B scripts/oss_cli.py security pypi requests --version 2.31.0 --json
python -B scripts/oss_cli.py security batch-osv npm '@scope/pkg@1.0.0' '@scope/pkg@2.0.0' --json
```

示例包与版本仅演示语法。实际检查应使用目标项目解析出的包版本。批量 `name@version` 支持 npm scoped 名称；省略版本的查询不证明某个安装版本的状态。

单包结果：

```json
{"status":"ok","ecosystem":"PyPI","package":"example","version":"1.0.0","vulnerabilities":[],"error":null}
```

- 单包 `status` 为 `ok` 或 `error`；批量为 `ok`、`partial` 或 `error`，并在 `results` 中保留每次查询。
- 必须先读 `status`。`vulnerabilities: null` 表示没有有效响应；错误状态下的数组只是已取到的部分记录。
- 请求失败、格式异常或分页不完整不能输出 Clean。分页会继续查询，重复分页令牌或超过上限则标记不完整。
- 查询全部完成退出 `0`，包括查到漏洞的情况；任何不完整查询退出 `1`；无效 CLI 参数退出 `2`。这不是以漏洞数量决定的阻断门禁。
- JSON 模式 stdout 是单个对象，诊断写 stderr。

Python 调用方注意：`query_osv_single`、`query_osv_batch` 现在返回上述结构化对象，不能再按裸漏洞列表或包名字典处理。

## 仍需结合来源解释

仓库评分是元数据启发式，不是漏洞扫描。部分治理布尔值仍不能区分实际缺失与无权访问；`security sbom` 是简化清单。完整 SBOM、锁文件依赖图与可达性分析尚未实现。

`--offline` 仅适用于仓库评估、比较和文档分析路径，允许读取过期缓存并禁止联网；`security` 没有隐含离线模式。离线事实必须标注为历史证据。

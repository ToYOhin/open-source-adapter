# 项目结构与工作流程

Open Source Adapter 由按需读取的技能说明和标准库 Python CLI 组成。技能帮助 GPT 理解用户的选型或接入目标；脚本负责采集、计算、生成文件和执行明确请求的验证。项目自身不调用 GPT API，也没有后台任务调度器。

本文描述当前模块边界及本批可靠性改进；相关工具定位和一手资料见[对比分析](comparison.md)。

## 目录与职责

```text
open-source-adapter/
├── SKILL.md                 # 任务入口、按需加载、证据与完成边界
├── agents/openai.yaml       # 技能界面元数据和默认提示
├── prompts/                 # evaluate / security / analyze / integrate / maintain
├── references/              # 决策需要时才读取的许可证与集成参考
├── scripts/
│   ├── oss_cli.py           # 七个子命令的分发入口
│   ├── oss_eval.py          # 获取仓库信息、五维评分和结果渲染
│   ├── oss_score.py         # 自定义权重、批量评分、已存 JSON 重评分
│   ├── oss_compare.py       # 调用评分后排序、比较和建议
│   ├── oss_scoring.py       # 评分维度及可重复的计算规则
│   ├── oss_platform.py      # GitHub / GitLab 适配与令牌解析
│   ├── oss_cache.py         # API 响应的本地 JSON 缓存
│   ├── oss_analyze.py       # README / CHANGELOG 提取与维护状态启发式
│   ├── oss_security.py      # OSV、GitHub 安全设置、简化依赖清单
│   ├── oss_quickstart.py    # 临时工作目录中安装与冒烟测试
│   ├── oss_integrate.py     # TS / JS / Python / Go / Rust 模板生成
│   └── oss_common.py        # 共享参数与报告输出
├── tests/                   # 单元、CLI 与回归验证
├── examples/                # 示例输入、集成样例
├── docs/                    # 架构、对比与路线图
└── .github/workflows/       # 仓库持续集成
```

## 模块调用关系

实线表示实际调用或数据依赖。`security` 的 HTTP 查询独立于平台适配器；它只复用令牌解析，不能假定自动获得 `eval` 的缓存和离线行为。

```mermaid
flowchart TD
    CLI[oss_cli.py] --> E[eval]
    CLI --> S[score]
    CLI --> C[compare]
    CLI --> A[analyze]
    CLI --> V[security]
    CLI --> Q[quickstart]
    CLI --> I[integrate]
    C --> S
    S --> ER[eval 的结果类型与渲染]
    E --> R[oss_scoring.py]
    S --> R
    E --> P[oss_platform.py]
    S --> P
    A --> P
    P --> K[oss_cache.py]
    P --> H[GitHub / GitLab API]
    S --> J[已保存的 eval JSON]
    V --> O[OSV / GitHub HTTP 查询]
    V --> L[requirements 或包管理器清单]
    Q --> X[外部包管理器与用户指定冒烟测试]
    I --> F[项目内适配层模板文件]
    E --> OUT[oss_common.py 报告输出]
    S --> OUT
    C --> OUT
    A --> OUT
```

`eval` 和在线 `score` 当前分别组织采集步骤，共用评分函数；这不是一个统一的采集流水线。`score --from-eval` 才是从已有报告直接重评分的路径。

## GPT 使用技能时的流程

此图是技能规定的工作方式，不代表 CLI 内置模型、自动批准操作或自动执行全部阶段。

```mermaid
flowchart TD
    U[用户目标、已有授权、目标版本与环境] --> N{已有材料是否足够回答}
    N -->|足够| ANS[直接给出结论与依据]
    N -->|需要补证| M[只读取相关 workflow]
    M --> T{选择当前任务路径}
    T -->|选型或比较| E[需求匹配 + 定向查证或 eval / score / compare]
    T -->|漏洞与清单| V[security + 明确生态、包名、版本]
    T -->|文档与维护| A[analyze + 阅读相关原文]
    T -->|安装、接入、升级| I[按授权安装、改动与验证]
    E --> D[保存完整证据、来源和错误]
    V --> D
    A --> D
    I --> D
    D --> G{证据是否足够支持当前结论}
    G -->|足够| C[紧凑摘要 + 实际验证 + 重要边界]
    G -->|存在缺口| UNKNOWN[显式标注未知、失败或未验证]
    UNKNOWN --> B{缺口是否实质影响任务完成}
    B -->|否| C
    B -->|是| F[只补查缺失证据或完成所需验证]
    F --> D
    C --> END[达到用户要求后结束]
```

`eval`、`score`、`compare`、`analyze` 可用 `--output` 保存报告，用 `--quiet` 抑制报告 stdout；诊断仍保留在 stderr。`--quiet` 必须配合 `--output`，不能与 `--summary` 同用。

`eval` / `score` 的 `--summary` 在 stdout 输出紧凑 JSON，保留 URL、总分、等级、关注项、建议和证据说明；同时指定 `--output` 时，文件保存完整 JSON。重新调整权重时使用完整 `eval` JSON。摘要只减少读取量，不会减少已经执行的网络采集，也不适合作为完整原始证据的替代品。

批量查询失败时，报告文件保留失败 URL 与原因，命令非零退出。`score --batch` 的成功 JSON 保持原有列表格式；存在失败时改用包含 `status`、`results`、`errors` 的对象。`compare` 的 CSV 用 `UNKNOWN` 等级和空分数表示失败项，避免把无法评估的项目当成零分项目。

## 证据与验证边界

| 路径 | 能说明什么 | 仍需注意 |
|---|---|---|
| 仓库评分 | 五个维度的启发式分数、采集到的字段 | 不是软件适配性或安全性的证明；总分不能代替关键事实 |
| 平台缓存 / 离线 | 重用本地已有响应；离线缺失时不发网络请求 | 缓存可能过期，报告日期不能自动等同每项证据采集日期 |
| OSV 查询 | 指定包及可选版本的已知漏洞查询结果 | 请求失败必须保留错误；未查到匹配项不等于不存在漏洞 |
| GitHub 安全设置 | 文件与 API 暴露的配置线索 | 现有部分布尔字段仍不能区分无权限、请求失败和实际缺失 |
| `security sbom` | 简化的包清单 | 不是完整 SPDX / CycloneDX SBOM；requirements 约束不等于已安装版本；Python 回退可能列出当前解释器环境 |
| `quickstart` | 当次安装与指定冒烟测试的真实退出状态 | 临时目录不是操作系统安全沙箱；安装脚本仍可执行外部代码 |
| `integrate` | 指定语言的适配层骨架 | 生成完成不等于业务 API 接通，仍需补实现并在目标项目验证 |

本批对 OSV 查询失败、pip 隔离失败和模板生成补充了回归保护；并未把所有采集字段迁移成统一的三态证据模型。解释报告时应结合 stderr 与字段来源，不能把所有 `false` 一律表述成“已确认不存在”。

代码变更按[贡献约定](../CONTRIBUTING.md)运行受影响验证和项目要求的全套测试；纯文档核对路径、命令与流程一致性即可。第三方安装验证、真实模型 token A/B 测量和发布状态需要各自的实际记录。

# 开源项目评估

## 核心原则
- **先评估，再集成**：不盲目引入，先判断质量、活跃度、许可证、安全健康度。
- **五维评分**：License + Activity + Community + Governance + Risk = 100 分，输出 A-F 等级。

## 评分维度

| 维度 | 默认权重 | 说明 |
|------|----------|------|
| License | 15% | MIT/Apache-2.0/BSD 满分；GPL 降分；NOASSERTION 需人工审核 |
| Activity | 25% | 最近 commit、release 频率 (12mo)、issue 健康度 |
| Community | 20% | Stars、Forks、贡献者数量（bus factor） |
| Governance | 25% | SECURITY.md、CI/SAST、Branch Protection、PR Review、依赖更新工具、签名提交 |
| Risk | 15% | 是否归档、二进制产物、许可证未检测、长期无更新 |

## 平台支持

脚本默认支持以下平台 URL：
- **GitHub**：`https://github.com/owner/repo`
- **GitLab.com**：`https://gitlab.com/owner/repo`
- **自建 GitLab**：`https://gitlab.example.com/owner/repo`（需配合 `--gitlab-url` 指定 base URL）

> GitLab 项目若无 Security Advisories，Risk 维度会自动降级（-10 分），以反映平台差异。

## 脚本用法

### oss_eval.py — 基础五维评分

```bash
python scripts/oss_eval.py https://github.com/axios/axios
python scripts/oss_eval.py https://github.com/axios/axios --json --output eval.json

# GitLab.com
python scripts/oss_eval.py https://gitlab.com/gitlab-org/gitlab-runner --json

# 自建 GitLab
python scripts/oss_eval.py https://gitlab.example.com/group/project --gitlab-url https://gitlab.example.com --json

# 通用参数
python scripts/oss_eval.py <url> --no-cache     # 强制刷新
python scripts/oss_eval.py --clear-cache          # 清空本地缓存
```

输出：总分 (0-100)、A-F 等级、各维度明细、concerns、recommendations。

### oss_score.py — 定制权重 / 批量评估 / 预设场景

```bash
# 从已有 eval JSON 重新评分
python scripts/oss_score.py --from-eval eval.json --weights "Community:30,Activity:20"

# 独立评估并调整权重
python scripts/oss_score.py https://github.com/axios/axios --weights "License:20,Risk:25"

# 使用预设权重场景
python scripts/oss_score.py https://github.com/axios/axios --preset enterprise   # 提高 Governance + Risk
python scripts/oss_score.py https://github.com/axios/axios --preset startup      # 提高 Activity + Community

# 批量评估
python scripts/oss_score.py --batch urls.txt --output scores.md
```

权重字符串格式：`维度名:数值,维度名:数值`。未指定的维度使用默认值，总和自动归一化为 100。
**预设权重对照**：

| 预设 | License | Activity | Community | Governance | Risk | 适用场景 |
|------|---------|----------|-----------|------------|------|----------|
| default | 15 | 25 | 20 | 25 | 15 | 通用评估 |
| enterprise | 10 | 20 | 15 | 35 | 20 | 企业级治理与安全优先 |
| startup | 10 | 35 | 25 | 20 | 10 | 快速迭代、社区活跃优先 |


### oss_compare.py — 多项目并行对比（支持混合平台）

```bash
# 命令行直接对比
python scripts/oss_compare.py <url1> <url2> --output compare.md

# 从文件批量对比 + 自动推荐（可混合 GitHub / GitLab URL）
python scripts/oss_compare.py --from-file urls.txt --recommend --top 3

# JSON 输出（便于 CI 集成）
python scripts/oss_compare.py --from-file urls.txt --json
```

输出：排名表格、决策矩阵、最佳维度标注、避免建议。

## Red Flag 自动提醒

- GPL/AGPL 许可证：检查与项目的兼容性
- 最新 commit > 365 天：项目可能无人维护
- 无 SECURITY.md：发现漏洞时无披露渠道
- 单贡献者：bus factor 风险
- Release 包含未签名二进制：生产环境谨慎使用
- GitLab 项目无 Security Advisories：Risk 维度已自动降级，建议额外人工审计

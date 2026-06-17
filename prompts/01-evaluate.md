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

## 脚本用法

### oss_eval.py — 基础五维评分

```bash
python scripts/oss_eval.py https://github.com/axios/axios
python scripts/oss_eval.py https://github.com/axios/axios --json --output eval.json
python scripts/oss_eval.py <url> --no-cache     # 强制刷新
python scripts/oss_eval.py --clear-cache          # 清空本地缓存
```

输出：总分 (0-100)、A-F 等级、各维度明细、concerns、recommendations。

### oss_score.py — 定制权重 / 批量评估

```bash
# 从已有 eval JSON 重新评分
python scripts/oss_score.py --from-eval eval.json --weights "Community:30,Activity:20"

# 独立评估并调整权重
python scripts/oss_score.py https://github.com/axios/axios --weights "License:20,Risk:25"

# 批量评估
python scripts/oss_score.py --batch urls.txt --output scores.md
```

权重字符串格式：`维度名:数值,维度名:数值`。未指定的维度使用默认值，总和自动归一化为 100。

### oss_compare.py — 多项目并行对比

```bash
# 命令行直接对比
python scripts/oss_compare.py <url1> <url2> --output compare.md

# 从文件批量对比 + 自动推荐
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

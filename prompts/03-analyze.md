# 文档分析与维护状态评估

## 核心原则
- **README 是第一手信息**：安装方式、使用示例、社区规范都在里面。
- **CHANGELOG 看风险**：Breaking Changes、弃用、安全修复决定升级策略。

## 脚本用法

### oss_analyze.py — 自动提取 README / CHANGELOG

```bash
python scripts/oss_analyze.py https://github.com/axios/axios
python scripts/oss_analyze.py https://github.com/axios/axios --json
python scripts/oss_analyze.py <url> --token ghp_xxx
```

## 提取内容

### README
- **项目描述**：H1 后的第一段非空文本
- **安装命令**：`## Installation` 后的第一个代码块
- **使用示例**：`## Usage` / `## Example` 后的第一个代码块
- **徽章**：前 20 行中的 Markdown 图片链接
- **社区规范**：是否提及 CONTRIBUTING.md、Code of Conduct

### CHANGELOG
支持文件名：`CHANGELOG.md`、`CHANGES.md`、`HISTORY.md`、`NEWS.md` 及其 `.rst` 和无后缀版本。

- **版本号与日期**：`## [1.2.3] - 2024-01-01` 或 `## 1.2.3 (2024-01-01)`
- **Breaking Changes**：关键词 "breaking" / "incompatible" / "removed"
- **弃用信息**：关键词 "deprecat"
- **安全修复**：关键词 "security" / "CVE" / "vulnerab"

### 维护状态

| 状态 | 条件 | 建议 |
|------|------|------|
| active | 最近 commit <= 30 天 | 安全采纳 |
| slowing | 最近 commit 30~90 天 | 持续关注 |
| stale | 最近 commit 90~365 天 | 考虑替代方案 |
| unmaintained | 最近 commit > 365 天 | 新项目避免使用 |
| archived | 仓库已归档 | 立即评估替代方案 |

## 输出格式

- **Markdown**：结构化报告，含描述、安装、用法、仓库健康度、CHANGELOG 摘要、推荐行动
- **JSON**：便于程序化消费和 CI 集成

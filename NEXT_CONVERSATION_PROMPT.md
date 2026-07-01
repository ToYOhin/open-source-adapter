# open-source-adapter 新对话启动 Prompt

## 当前状态（已验证）

- **Repo**: H:\codex-output\open-source-adapter-tmp（master，PRIVATE 已推送）
- **Remote**: https://github.com/ToYOhin/open-source-adapter（commit e544fba）
- **Tests**: 126 passed
- **Skill**: C:\Users\HP\.codex\skills\open-source-adapter\

## 项目概况

纯标准库 + urllib.request 的开源项目评估工具，支持 GitHub/GitLab，含五维评分、缓存、对比、安全审计。

## 下一步选项（挑一个推进）

- **A. 补测试缺口**：创建 tests/test_oss_compare.py，覆盖 evaluate_repo mock 调用、render 输出、recommendations 边界。目标 140+ tests。
- **B. 统一 API 层**：让 oss_eval.py 的评分逻辑完全通过 oss_platform adapter 获取数据，淘汰内部 github_api()。目标 oss_eval.py 降至 600 行以下。
- **C. 统一 CLI 入口**：创建 scripts/oss_cli.py 子命令（eval|compare|score|analyze|security|integrate），旧入口保留为 thin wrapper。目标减少 6 个独立 main() 的重复样板。
- **D. Prompt JSON 集成**：更新 prompts/01-evaluate.md，说明如何消费 oss_eval.py --json 输出作为 LLM 输入。
- **E. 报告导出**：为 oss_compare.py 或 oss_eval.py 添加 --format html|csv|sarif，纯标准库实现。

## 约束（不变）

- 纯标准库 + urllib.request，不引入第三方依赖
- GitHub 行为 100% 向后兼容，126 现有测试必须保持通过
- 用 Python 写含中文文件，不用 PowerShell Set-Content

## 验证命令

```powershell
cd H:\codex-output\open-source-adapter-tmp
python -m pytest tests/ -v
python scripts/oss_eval.py https://github.com/axios/axios --json
python scripts/oss_eval.py https://gitlab.com/gitlab-org/gitlab-runner --json
```

## 提交与同步

完成后执行：

```powershell
cd H:\codex-output\open-source-adapter-tmp
git add -A
git commit -m "feat: Stage X - DESCRIPTION"
git push origin master

Copy-Item -Recurse -Force scripts\* C:\Users\HP\.codex\skills\open-source-adapter\scripts\
Copy-Item -Recurse -Force tests\*     C:\Users\HP\.codex\skills\open-source-adapter\tests\
Copy-Item -Recurse -Force prompts\*   C:\Users\HP\.codex\skills\open-source-adapter\prompts\
Copy-Item -Force SKILL.md             C:\Users\HP\.codex\skills\open-source-adapter\SKILL.md
Copy-Item -Force PROJECT_REVIEW.md    C:\Users\HP\.codex\skills\open-source-adapter\PROJECT_REVIEW.md
Copy-Item -Force NEXT_STAGE_PROMPT.md  C:\Users\HP\.codex\skills\open-source-adapter\NEXT_STAGE_PROMPT.md
Copy-Item -Force PROJECT_STRUCTURE.md  C:\Users\HP\.codex\skills\open-source-adapter\PROJECT_STRUCTURE.md
Copy-Item -Force ROADMAP.md           C:\Users\HP\.codex\skills\open-source-adapter\ROADMAP.md
Copy-Item -Force NEXT_CONVERSATION_PROMPT.md C:\Users\HP\.codex\skills\open-source-adapter\NEXT_CONVERSATION_PROMPT.md
```

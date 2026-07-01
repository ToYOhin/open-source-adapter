# open-source-adapter 推进路线（Roadmap）

> 基于 commit e544fba，126 测试全部通过。

---

## 已完成

| Stage | 内容 | Commit |
|-------|------|--------|
| Stage 6 | 核心脚本 + 缓存 + 五维评分 | ba28658 |
| Stage 7 | GitLab 适配器、缓存增强、评分预设、公共 CLI 提取 | e544fba |

---

## 待完成（按优先级排序）

### Stage 8：补测试缺口（风险最低，防回归）

- [ ] 创建 tests/test_oss_compare.py
- [ ] 覆盖 evaluate_repo mock 调用、URL 解析、权重传入、render 输出
- [ ] 覆盖 generate_recommendations 边界条件

**交付物**：
- tests/test_oss_compare.py（~120 行）
- 测试数从 126 提升到 140+

**验证**：

    cd H:\\codex-output\\open-source-adapter-tmp
    python -m pytest tests/ -v
    # Expected: 140+ passed

---

### Stage 9：统一 API 层（技术债清理）

- [ ] 让 oss_eval.py 的评分逻辑完全通过 adapter 获取数据
- [ ] 移除 oss_eval.py 内部的 github_api() 函数
- [ ] 确保 GitHubAdapter 提供 fetch_repo_info、fetch_commits、fetch_releases、fetch_file 等方法
- [ ] 更新 oss_analyze.py 同样走 adapter

**交付物**：
- oss_eval.py 行数降至 600 以下
- 删除 github_api() 函数

**验证**：

    python -m pytest tests/ -v
    python scripts/oss_eval.py https://github.com/axios/axios --json
    python scripts/oss_eval.py https://gitlab.com/gitlab-org/gitlab-runner --json

---

### Stage 10：拆分评分模块（降低单文件复杂度）

- [ ] 将 score_license、score_activity、score_community、score_governance、score_risk 从 oss_eval.py 拆到 oss_scoring.py
- [ ] oss_eval.py 只保留编排逻辑（evaluate + main）
- [ ] oss_score.py 导入来源改为 oss_scoring.py

**交付物**：
- scripts/oss_scoring.py（~200 行）
- oss_eval.py 降至 500 行以下

**验证**：

    python -m pytest tests/ -v
    # 所有评分相关测试保持通过

---

### Stage 11：统一 CLI 入口（架构优化）

- [ ] 创建 scripts/oss_cli.py，子命令：eval、score、compare、analyze、security、integrate
- [ ] 现有入口文件保留为向后兼容的 thin wrapper（直接 import + main()）
- [ ] 新增子命令时只需在 oss_cli.py 注册，无需复制 argparse 样板

**交付物**：
- scripts/oss_cli.py（~150 行）
- 旧入口点行为 100% 不变

**验证**：

    python scripts/oss_eval.py https://github.com/axios/axios --json
    python scripts/oss_cli.py eval https://github.com/axios/axios --json
    # 两者输出一致

---

### Stage 12：Prompt JSON 集成 + 报告导出（功能扩展）

- [ ] 更新 prompts/01-evaluate.md，说明如何消费 oss_eval.py --json 输出
- [ ] 为 oss_compare.py 添加 --format html|csv|sarif
- [ ] 纯标准库实现 HTML/CSV 生成（不含第三方依赖）

**交付物**：
- 更新的 prompts/01-evaluate.md
- oss_compare.py 新增 --format 参数

**验证**：

    python scripts/oss_compare.py --from-file urls.txt --format csv --output compare.csv
    # 文件存在且格式正确

---

## 通用约束（所有 Stage）

- 纯标准库 + urllib.request，不引入第三方依赖
- GitHub 行为 100% 向后兼容
- 所有现有测试必须保持通过
- 用 Python 写含中文文件，不用 PowerShell Set-Content

## 提交模板

    cd H:\\codex-output\\open-source-adapter-tmp
    git add -A
    git commit -m MSG_PLACEHOLDER
    git push origin master

    Copy-Item -Recurse -Force scripts\\* C:\\Users\\HP\\.codex\\skills\\open-source-adapter\\scripts\\
    Copy-Item -Recurse -Force tests\\*     C:\\Users\\HP\\.codex\\skills\\open-source-adapter\\tests\\
    Copy-Item -Recurse -Force prompts\\*   C:\\Users\\HP\\.codex\\skills\\open-source-adapter\\prompts\\
    Copy-Item -Force SKILL.md             C:\\Users\\HP\\.codex\\skills\\open-source-adapter\\SKILL.md
    Copy-Item -Force PROJECT_REVIEW.md    C:\\Users\\HP\\.codex\\skills\\open-source-adapter\\PROJECT_REVIEW.md
    Copy-Item -Force NEXT_STAGE_PROMPT.md  C:\\Users\\HP\\.codex\\skills\\open-source-adapter\\NEXT_STAGE_PROMPT.md
    Copy-Item -Force PROJECT_STRUCTURE.md  C:\\Users\\HP\\.codex\\skills\\open-source-adapter\\PROJECT_STRUCTURE.md
    Copy-Item -Force ROADMAP.md           C:\\Users\\HP\\.codex\\skills\\open-source-adapter\\ROADMAP.md

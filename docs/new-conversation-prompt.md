# New Conversation Prompt

Copy this into a fresh Codex window when continuing long-term maintenance:

```text
接手仓库：H:\codex-output\open-source-adapter-tmp

目标：长期维护 open-source-adapter。先核实现状，再做小步可验证改动；不要大重构，不要重新把内部阶段文档塞回仓库根目录。

请先阅读：
- docs/maintenance-handoff.md
- README.md
- SKILL.md
- CHANGELOG.md
- RELEASE_NOTES.md

当前已知基线：
- GitHub repo: https://github.com/ToYOhin/open-source-adapter
- default branch: master
- latest known commit: c2fc83c
- latest release: v0.1.1
- latest known CI: GitHub Actions run 28849510997 success
- local tests: python -m pytest tests/ -q -> 192 passed
- local skill mirror: C:\Users\HP\.codex\skills\open-source-adapter

必须先重新验证，因为这些事实可能已经变化：
cd H:\codex-output\open-source-adapter-tmp
git status --short
git fetch --tags
git rev-parse --short HEAD
git rev-parse --short origin/master
gh run list --repo ToYOhin/open-source-adapter --limit 3
gh release view v0.1.1 --repo ToYOhin/open-source-adapter --json tagName,name,url,publishedAt
python -m pytest tests/ -q

维护约束：
- 保持 runtime standard-library only。
- 保留 scripts/oss_cli.py 统一入口和各 direct script wrapper 的兼容性。
- 行为变更必须补或更新测试。
- Windows/PowerShell 优先，注意控制台编码。
- 不覆盖用户未提交改动。
- repo 改动完成后，同步 C:\Users\HP\.codex\skills\open-source-adapter 并在镜像里再跑 python -m pytest tests/ -q。

推荐下一步选项：
A. 观察和补强 CSV 输出使用体验，不急着做 HTML/SARIF。
B. 如果 CSV 已稳定，才推进 --format html / --format sarif。
C. 补 examples/ 下的真实 eval.json / compare.csv 示例。
D. 评估是否需要 pyproject.toml 和 pip-installable CLI；默认先不做。
E. 小幅增强 security / SBOM / OSV 路径，避免大范围重构。

交付要求：
- 小步提交，commit message 清楚。
- 运行本地测试和必要 CLI smoke。
- 推送后等待 GitHub Actions 绿。
- 如果发 release，先 tag，再 gh release create，最后确认 release/latest 状态。
- 最后同步本机 skill 镜像，并在最终回复里列出 commit、CI run、测试结果、镜像同步结果。
```


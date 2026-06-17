# 安全审计

## 核心原则
- **引入前必做**：不经安全审计直接引入生产环境是禁止的。
- **多层检查**：已知 CVE、GitHub 安全 posture、SBOM 依赖深度。

## 脚本用法

### CVE 漏洞扫描（OSV 数据库）

```bash
# 单个包
python scripts/oss_security.py pypi requests --version 2.31.0
python scripts/oss_security.py npm lodash

# 批量查询（自动 polite delay）
python scripts/oss_security.py batch-osv pypi requests urllib3 certifi flask
```

返回：已知 CVE 列表及严重程度（CRITICAL / HIGH / MEDIUM / LOW）。

### GitHub 仓库安全 posture

```bash
python scripts/oss_security.py github axios/axios --token ghp_xxx
```

检查项：
- SECURITY.md 是否存在
- CI 工作流、SAST（CodeQL/Semgrep/Snyk）
- Branch Protection、PR Review 要求
- Dependabot / Renovate 配置
- 签名提交比例
- Release 签名、贡献者数量、二进制产物

### SBOM 与依赖深度

```bash
python scripts/oss_security.py sbom . --pm npm
python scripts/oss_security.py sbom . --pm pnpm
python scripts/oss_security.py sbom . --pm pip
python scripts/oss_security.py sbom . --pm uv
python scripts/oss_security.py sbom . --pm cargo
```

生成最小软件物料清单，统计传递依赖数量。超过 50 个传递依赖时提醒供应链攻击面。

## 安全红线

| 情况 | 处置 |
|------|------|
| 已知高危 CVE 未修复 | 禁止引入，除非有官方补丁或明确缓解措施 |
| Release 包含未签名二进制 | 生产环境谨慎，优先从源码构建 |
| 无 SECURITY.md | 发现漏洞时无披露渠道，风险自担 |
| 单贡献者 | bus factor 高，评估内部维护能力 |
| 传递依赖 > 50 | 供应链攻击面大，需额外审查 |

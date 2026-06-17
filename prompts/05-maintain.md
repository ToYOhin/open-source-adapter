# 维护策略

## 核心原则
- **记录技术债**：每个引入的库都要记录"为什么引入"和"预期替代方案"。
- **监控版本更新**：让已知 CVE 在代码库中长期存在是禁止的。
- **有回退预案**：新库导致生产问题时，能通过配置开关快速回退。

## 版本锁定策略

**pin 精确版本**：
- 核心基础设施库（数据库驱动、HTTP 客户端、序列化库）
- 曾经发生过 breaking change 的库
- 安全敏感库（加密、认证）

**使用 semver range**：
- 工具类库（lodash、date-fns）
- 有良好 CHANGELOG 和 release note 的成熟项目
- 团队有自动化测试覆盖的领域

```toml
# Python
"requests>=2.31.0,<3.0.0"   # semver range
"cryptography==42.0.0"       # pinned
```

```json
// Node.js
"axios": "^1.6.0"    // semver range
"bcrypt": "5.1.1"    // pinned
```

## 升级监控

**Dependabot**（`.github/dependabot.yml`）：
```yaml
version: 2
updates:
  - package-ecosystem: "npm"
    directory: "/"
    schedule:
      interval: "weekly"
    open-pull-requests-limit: 5
```

**Renovate**（`renovate.json`）：
```json
{
  "extends": ["config:base"],
  "schedule": ["before 9am on monday"],
  "packageRules": [
    {"matchUpdateTypes": ["minor", "patch"], "automerge": true}
  ]
}
```

**升级检查清单**：
- [ ] 阅读 CHANGELOG / release notes
- [ ] 在 staging 环境跑完全量测试
- [ ] 检查是否有 breaking change 影响适配层
- [ ] 确认没有新的传递依赖引入

## 回退预案

**Feature Flag 降级**：
```typescript
const config = { useNewCache: process.env.USE_NEW_CACHE === "true" };
const cache = config.useNewCache ? new RedisCache() : new InMemoryCache();
```

**版本回退命令**：
```bash
npm install <package>@<previous-version>
pip install "<package>==<previous-version>"
cargo update -p <crate> --precise <version>
```

## 技术债记录模板

在项目中维护 `ADOPTED_LIBS.md`：

```markdown
## axios (HTTP 客户端)
- **引入日期**: 2024-06-01
- **引入原因**: 需要统一 HTTP 请求层，支持拦截器和自动重试
- **评估结果**: MIT 许可证，109K stars，活跃维护，无已知高危 CVE
- **适配层**: `src/adapters/http-client.ts`
- **版本策略**: pinned to 1.6.0 (核心基础设施)
- **预期替代方案**: 未来可能替换为 fetch + 自研中间件
- **维护责任人**: @username
- **下次 review 日期**: 2025-06-01
```

# 集成与适配层

## 核心原则
- **最小依赖**：优先用包管理器安装，避免手动拷贝代码或 git submodule。
- **隔离适配层**：在业务代码和开源库之间加一层薄 wrapper，方便未来替换或升级。
- **验证优先**：集成后必须跑通最小验证（测试、demo、类型检查）。

## 集成方案选择

| 场景 | 推荐方式 | 说明 |
|---|---|---|
| npm/JS 库 | `npm install` / `pnpm add` | 版本锁定 |
| Python 库 | `pip install` / `uv add` | 写入 requirements.txt / pyproject.toml |
| Go 模块 | `go get` | 直接引入 module |
| Rust crate | `cargo add` | 写入 Cargo.toml |
| 必须改源码 | `fork` 或 `patch-package` | 记录改动，方便后续同步 |
| 无包管理器 | `git submodule` 或 vendored copy | 最后手段，需记录版本和来源 |

**禁忌**：不要把整个开源项目源码直接复制粘贴到业务代码目录中。

## 脚本用法

### oss_quickstart.py — 临时目录快速实验

```bash
python scripts/oss_quickstart.py npm lodash --import-test "console.log(1)"
python scripts/oss_quickstart.py pnpm lodash --import-test "console.log(1)"
python scripts/oss_quickstart.py pip requests --import-test "import requests"
python scripts/oss_quickstart.py uv requests --import-test "import requests"
python scripts/oss_quickstart.py cargo serde
```

Windows 注意：
- pip 默认创建 venv，超时可用 `--no-venv` 跳过
- 支持 `--timeout` 控制超时
- npm/pnpm/yarn/uv 自动识别 Windows 的 `.cmd`/`.exe` 后缀

实验通过标准：安装无报错、Quick Start 能跑通、核心 API 调用成功。

### oss_integrate.py — 自动生成适配层模板

```bash
python scripts/oss_integrate.py --project . --language ts --package axios --adapter-name http-client
python scripts/oss_integrate.py --project . --language py --package requests --adapter-name http-client
python scripts/oss_integrate.py --project . --language go --package net/http --adapter-name http-client
python scripts/oss_integrate.py --project . --language js --package axios --adapter-name http-client
python scripts/oss_integrate.py --project . --language rs --package reqwest --adapter-name http-client
```

生成文件：
- `src/adapters/<adapter-name>.<ext>` — 接口定义 + 封装实现 + 错误转换
- `src/adapters/<adapter-name>_test.<ext>` — 最小测试模板

## 适配层职责

1. **封装核心调用**：暴露项目需要的接口，隐藏库的复杂 API
2. **统一错误处理**：将库的错误转换为自己的错误类型
3. **配置收敛**：把该库的所有配置项集中在适配层初始化中
4. **版本隔离**：如果未来需要替换库，只需修改适配层

## 集成后验证清单

- [ ] 类型检查：`tsc --noEmit` / `mypy` / `cargo check`
- [ ] 安装验证：删除依赖后重新安装，确认恢复
- [ ] 测试覆盖：运行适配层测试，验证接口正常工作
- [ ] 构建验证：确认集成后构建仍能通过

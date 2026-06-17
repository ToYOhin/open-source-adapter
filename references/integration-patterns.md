# 开源项目集成模式库

按语言和工具链分类的具体集成示例。

## Node.js / npm / pnpm

### 标准安装
```bash
npm install <package>
# 或
pnpm add <package>
```

### 类型声明缺失时
```bash
npm install -D @types/<package>
```

### 必须修改源码时
使用 `patch-package`：
```bash
npm install patch-package postinstall-postinstall
# 修改 node_modules 中的源码
npx patch-package <package>
# package.json 中添加 postinstall: "patch-package"
```

### 适配层示例（TypeScript）
```typescript
// src/adapters/logger.ts
import pino from "pino";

export interface Logger {
  info(msg: string, meta?: Record<string, unknown>): void;
  error(msg: string, err?: Error): void;
}

export function createLogger(level = "info"): Logger {
  const instance = pino({ level });
  return {
    info: (msg, meta) => instance.info(meta || {}, msg),
    error: (msg, err) => instance.error(err || {}, msg),
  };
}
```

## Python / pip / uv

### 标准安装
```bash
pip install <package>
# 或
uv add <package>
```

### 写入依赖文件
```bash
pip freeze > requirements.txt
# 或 uv 自动维护 pyproject.toml
```

### 适配层示例
```python
# src/adapters/cache.py
from typing import Protocol
import redis

class Cache(Protocol):
    def get(self, key: str) -> str | None: ...
    def set(self, key: str, value: str, ttl: int = 300) -> None: ...

class RedisCache:
    def __init__(self, url: str):
        self._client = redis.from_url(url)

    def get(self, key: str) -> str | None:
        val = self._client.get(key)
        return val.decode() if val else None

    def set(self, key: str, value: str, ttl: int = 300) -> None:
        self._client.setex(key, ttl, value)
```

## Go

### 标准引入
```bash
go get github.com/user/repo
```

### 适配层示例
```go
// adapters/storage.go
type Storage interface {
    Get(ctx context.Context, key string) ([]byte, error)
    Put(ctx context.Context, key string, data []byte) error
}

type S3Adapter struct {
    client *s3.Client
    bucket string
}

func (a *S3Adapter) Get(ctx context.Context, key string) ([]byte, error) {
    // wrap s3.GetObject
}
```

## Rust

### 标准引入
```bash
cargo add <crate>
```

## 必须 Fork 的场景

1. **需要修改核心逻辑** 且 上游不接受 PR 或 PR 周期太长
2. **安全补丁** 需要立即生效
3. **移除不需要的功能** 以减少二进制体积

Fork 后维护 checklist：
- [ ] 记录 fork 原因和改动点
- [ ] 保留上游 remote，定期 `git fetch upstream`
- [ ] 用 tag 标记自己使用的版本
- [ ] 如果改动了 API，在适配层做兼容

## Git Submodule（最后手段）

```bash
git submodule add https://github.com/user/repo.git third_party/repo
git submodule update --init --recursive
```

注意事项：
- 所有协作者必须记得 `git submodule update`
- CI 中需要加 `--recursive` 或显式初始化 submodule
- 避免在 submodule 中直接修改代码

# Example: Generate Go Adapter for go-redis

This example shows generating an adapter layer for the go-redis client.

## Generate Adapter

```bash
python scripts/oss_integrate.py --project . --language go --package github.com/redis/go-redis/v9 --adapter-name cache
```

Generated files:
- `src/adapters/cache.go` - Cache interface + go-redis implementation
- `src/adapters/cache_test.go` - Test template

## Generated Interface

```go
type Cache interface {
    Get(ctx context.Context, key string) ([]byte, error)
    Put(ctx context.Context, key string, data []byte) error
}
```

## Business Code Usage

```go
import "myproject/adapters"

func NewUserService(cache adapters.Cache) *UserService {
    return &UserService{cache: cache}
}

// Easy to swap implementations for testing
func TestUserService(t *testing.T) {
    mockCache := &MockCache{}
    svc := NewUserService(mockCache)
    // ... test without real Redis
}
```

## Why This Matters

If go-redis v10 introduces breaking changes, you only update `adapters/cache.go`.
All business code remains untouched.

# Example: Evaluate and Integrate axios

This example shows the complete workflow for evaluating and integrating the axios HTTP client library into a TypeScript project.

## Step 1: Evaluate

```bash
python scripts/oss_eval.py https://github.com/axios/axios --output axios-eval.md
```

Expected output highlights:
- License: MIT (safe for commercial use)
- Stars: 109K+ (high community trust)
- Security Policy: No SECURITY.md (minor concern)
- Dependency Update Tool: No (minor concern)
- Releases (12 months): Active

## Step 2: Security Audit

```bash
# Check for known CVEs in the npm package
python scripts/oss_security.py npm axios

# Check GitHub repo security posture
python scripts/oss_security.py github axios/axios
```

## Step 3: Quick Start

```bash
python scripts/oss_quickstart.py npm axios --import-test "const axios = require('axios'); console.log(axios.VERSION)"
```

## Step 4: Generate Adapter Layer

```bash
python scripts/oss_integrate.py --project . --language ts --package axios --adapter-name http-client
```

This generates:
- `src/adapters/http_client.ts` - Interface + implementation with error conversion
- `src/adapters/http_client_test.ts` - Jest test template

## Step 5: Business Code Uses Adapter (Not axios Directly)

```typescript
// Good: business code imports adapter
import { HttpClientImpl } from "./adapters/http_client";

const client = new HttpClientImpl({
  baseURL: "https://api.example.com",
  timeout: 5000,
});

const data = await client.get<User>("/users/1");

// Bad: do NOT do this in business code
// import axios from "axios";  // business code depends on specific library
```

## Step 6: Record Technical Debt

Add to `ADOPTED_LIBS.md`:

```markdown
### axios (HTTP Client)
- **Introduced**: 2026-06-17
- **Reason**: Unified HTTP request layer with interceptors and retry
- **License**: MIT
- **Adapter**: `src/adapters/http_client.ts`
- **Version Policy**: Pinned to 1.6.x (core infrastructure)
- **Next Review**: 2027-06-17
```

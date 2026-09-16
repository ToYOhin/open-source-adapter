# Integration choices

Use the project's existing tooling; these are choices, not a sequence.

| Need | Approach |
|---|---|
| Published package meets requirements | Existing package manager and lockfile |
| Volatile API crosses a meaningful boundary | Small adapter exposing only required behavior |
| Stable utility already fits | Direct use |
| Small upstream fix | Project-supported patch mechanism |
| Sustained source changes | Fork with a recorded upstream revision and patch set |
| No suitable package | Vendored source or submodule with explicit revision and license notices |

For Python, select the intended environment explicitly and update the existing manifest/lockfile. Do not overwrite requirements from an unrelated environment's `pip freeze`.

For copied or forked code, retain attribution and record source, version, local changes, and the practical update path. Use current package documentation for version-specific commands. Verify the behavior the product actually uses.

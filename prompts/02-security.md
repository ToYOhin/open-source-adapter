# Security evidence

Scope the check to the selected package version, repository, or project lockfile. Read only the relevant lane.

## Known vulnerabilities

```powershell
python -B $cli security pypi $package --version $version --json
python -B $cli security npm $package --version $version --json
python -B $cli security batch-osv PyPI 'requests@2.31.0' 'idna@3.10' --json
```

Use the actual locked versions; sample versions above are illustrative. Batch entries accept `name@version`, including npm scoped names. An unversioned query does not establish whether a locked version is affected.

Inspect `status` before `vulnerabilities`: single results are `ok` or `error`; batches can also be `partial`. Failed or incomplete lookups exit 1 and preserve any records already obtained. `null` means no valid vulnerability response; an error with an array is only partial evidence. Exit 0 means the query completed, not that the package has no vulnerabilities. Preserve identifiers, affected versions, and applicable fixes.

## Repository and dependencies

```powershell
python $cli security github $ownerRepo
python $cli security sbom $projectPath --pm npm
```

Use `sbom --help` for other managers. This is a minimal inventory: Python requirements parsing omits transitive resolution and may fall back to the active environment. Confirm which project/environment was measured; do not claim a complete SBOM.

Repository checks use metadata heuristics. Distinguish inaccessible settings from absent controls. Use existing credential configuration without printing secrets.

Report relevant findings, source/version/date, and coverage gaps. A source outage or missing SECURITY.md is not evidence that a package is vulnerable or safe.

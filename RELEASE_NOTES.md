# Unreleased: reliable analysis and focused workflows

This work is available from the development branch; no new release or tag is implied.

- Preserve full reports while printing compact summaries, or save quietly.
- Treat unavailable OSV evidence as an error; retain partial results and versioned batch identity.
- Make offline repository reads respect cache boundaries and protect installation/template operations.
- Include source-backed architecture and comparison documents under `docs/`.

Migration: consumers of OSV Python helpers must read `status` before `vulnerabilities`; incomplete score batch JSON returns a `status/results/errors` envelope rather than a success list. Successful score batch JSON and existing text command entrypoints remain supported. Generated files require `--force` to overwrite; Go `--package` must be a package identifier. See [output contracts](docs/output-contract.md).

# Open Source Adapter v0.1.1 (historical)

`v0.1.1` is a repository polish release for Open Source Adapter after the initial `v0.1.0` baseline.

## Highlights

- Added CSV output for multi-repository comparison with `oss_compare.py --format csv`.
- Documented how downstream agents and scripts should consume `oss_eval.py --json` and `oss_compare.py --json`.
- Refreshed the GitHub README with a shorter project pitch, badges, clearer commands, and current test/release status.
- Kept the repository root focused on user-facing documentation and tools.
- Kept HTML and SARIF report exports deferred until CSV output has more usage.

## Quality Bar

- `192` local tests.
- GitHub Actions matrix for Python 3.11, 3.12, and 3.14.
- Standard-library runtime only.
- Unified CLI plus compatibility wrapper entrypoints preserved.

## Known Limits

- This is not packaged for PyPI yet.
- GitLab metadata mapping is intentionally conservative.
- Branch protection and private security signals depend on GitHub token permissions.
- HTML and SARIF exports are planned for a later release.

## Recommended Verification

```powershell
python -m pytest tests/ -q
python scripts\oss_cli.py eval https://github.com/axios/axios --json
python scripts\oss_cli.py compare https://github.com/axios/axios https://github.com/nodejs/undici --format csv
python scripts\oss_cli.py security batch-osv PyPI requests
```

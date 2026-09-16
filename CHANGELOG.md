# Changelog

All notable changes to this project are documented here.

## Unreleased

### Reliable evidence and focused skill workflows

- Added compact JSON stdout for `eval/score --summary`, with full JSON retained by `--output`; added `--quiet` for eval, score, compare, and analyze.
- OSV single and batch queries now emit optional JSON status, preserve partial findings, follow pagination, and return a nonzero status on incomplete evidence. Batch packages accept `name@version`.
- **Python helper compatibility:** `query_osv_single` and `query_osv_batch` now return structured result objects instead of bare vulnerability collections. See `docs/output-contract.md`.
- Fixed GitLab raw-file offline/cache behavior, expired-cache reads, explicit refs, default-branch and CI detection, null licenses, and ignored comparison weights.
- Incomplete score/compare batches retain failed URLs in reports and exit nonzero. Incomplete score batch JSON uses an error envelope; complete batch JSON retains its legacy list format.
- Stopped pip experiments on virtual-environment failure; protected generated files with explicit `--force`, corrected Go package structure and Rust rendering.
- Isolated test caches and denied unmocked network calls. Separated deterministic CI gates from opt-in live API smoke checks.
- Simplified skill workflows, corrected interface metadata, and documented architecture, flowcharts, related tools, GPT analysis, and output contracts.

### Added

- Added machine-readable `eval` JSON and `compare` CSV examples with validation tests.
- Added an open-source roadmap under `docs/roadmap.md`.
- Added a Chinese usage guide in `read.md`.

### Changed

- Clarified public documentation and local-skill installation guidance.
- Reworked `read.md` into separate English and Simplified Chinese public guides.
- Added a prominent Simplified Chinese guide link to the README.

### Removed

- Removed superseded maintenance documentation from the public repository.

### Fixed

- Added `--output` support to `oss_analyze.py` so README/CHANGELOG analysis can be saved like other CLI commands.
- Fixed `security sbom --pm pip` to prefer the target project's `requirements.txt` before falling back to the current Python environment.

## v0.1.1 - 2026-07-07

### Added

- Documented JSON consumption guidance for `oss_eval.py --json` and `oss_compare.py --json`.
- Added `oss_compare.py --format csv` for spreadsheet-friendly comparison output.

### Changed

- Refreshed the GitHub landing page with a shorter README, badges, clearer quick-start commands, and current quality/release status.
- Updated release notes for the `v0.1.1` documentation and CSV-output release.
- Added `.pytest_cache/` to `.gitignore`.

### Removed

- Removed non-user-facing planning material from the repository root to keep the GitHub file list focused.

## v0.1.0 - 2026-07-03

Initial release candidate for the Open Source Adapter Codex skill and CLI toolkit.

### Added

- Unified CLI entrypoint: `oss_cli.py`.
- GitHub and GitLab platform adapter layer.
- Five-dimension project evaluation with A-F grading.
- Custom scoring presets for default, enterprise, and startup adoption.
- Multi-project comparison and recommendation flow.
- README/CHANGELOG maintenance analysis.
- OSV/CVE checks, GitHub security audit, and minimal SBOM generation.
- Quickstart smoke-test helper for npm, pnpm, yarn, pip, uv, and cargo.
- Adapter scaffolding templates for TypeScript, JavaScript, Python, Go, and Rust.
- Local cache with TTL, offline fallback, LRU size enforcement, and corrupt-file tolerance.
- Regression test suite covering 189 tests.
- GitHub Actions matrix for Python 3.11, 3.12, and 3.14.

### Changed

- Split pure scoring primitives into `scripts/oss_scoring.py`.
- Routed evaluation data fetching through `oss_platform` adapters.
- Preserved compatibility imports from `oss_eval.py`.
- Updated public documentation for the initial release flow.

### Fixed

- Python 3.11/3.12 CI compatibility for security reports.
- Real CLI crashes in score presets, analyze offline mode, and GitHub security token resolution.
- Windows console encoding failures in security report output.
- Legacy direct GitHub API path in `oss_eval.py`.

### Release Notes

- This release is intended for local Codex skill usage and direct script execution.
- The project remains standard-library only at runtime.
- PyPI packaging is not included in this release.

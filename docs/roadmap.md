# Open Source Adapter Roadmap

This public roadmap describes how Open Source Adapter can become easier to use, verify, and contribute to.

## Project Principles

- Keep runtime code standard-library only unless a future release explicitly changes that policy.
- Preserve `scripts/oss_cli.py` as the recommended unified entrypoint.
- Preserve direct script wrappers for existing users.
- Ship behavior changes with tests.
- Prefer small releases with clear migration notes over broad rewrites.

## Phase 1: Open-Source Readiness

Status: mostly complete.

- MIT license, README, changelog, release notes, security policy, contributing guide, and code of conduct are present.
- GitHub Actions runs tests across Python 3.11, 3.12, and 3.14.
- Issue templates, pull request template, Dependabot, and examples are present.
- The repository is public and ready for outside use.

Next refinements:

- Keep the public README focused on quick adoption.
- Periodically scan for committed secrets, cache files, and machine-local paths before releases.

## Phase 2: Installation And Packaging

Goal: make the CLI easy to install without weakening the local skill workflow.

- Add a minimal `pyproject.toml` only when packaging is actually needed.
- Expose a console script such as `oss-adapter`.
- Add version metadata and a `--version` command.
- Verify installation in a clean virtual environment.
- Document `pipx` or local editable install workflows.

Suggested release target: `v0.2.0`.

## Phase 3: Report Outputs

Goal: make results easier to consume in review, CI, and spreadsheets.

- Keep CSV stable and gather usage feedback.
- Add HTML report output for human review.
- Add SARIF output only after mapping findings to a clean SARIF schema.
- Add example outputs and regression tests for each format.

## Phase 4: Security And SBOM Depth

Goal: improve useful security signals while avoiding heavy dependencies.

- Expand OSV batch reporting and error handling.
- Improve SBOM package detection for common Python and JavaScript manifests.
- Add clearer severity summaries and remediation hints.
- Add tests for malformed vulnerability responses and offline behavior.

## Phase 5: Platform Coverage

Goal: make repository evaluation more consistent across hosts.

- Improve GitLab metadata mapping.
- Add better handling for branch protection and review requirements when tokens are available.
- Keep unauthenticated runs best-effort and explicit about missing signals.
- Consider additional forge adapters only after GitHub and GitLab paths are stable.

## Phase 6: Documentation And Examples

Goal: reduce the time from discovery to a useful first result.

- Add focused examples for evaluation, comparison, security, SBOM, quickstart, and adapter generation.
- Add a short troubleshooting guide for rate limits, tokens, cache behavior, and Windows console encoding.
- Keep examples deterministic enough for tests, while noting that live repository scores drift.

## Phase 7: Governance And Release Hygiene

Goal: make outside contribution and maintenance predictable.

- Keep SemVer-style release notes.
- Keep CI green before tagging.
- Use small pull requests or commits with scoped messages.
- Review community health and repository settings before each release.
- Keep installation instructions and release notes accurate for local-skill users.

## Near-Term Backlog

The current reliability increment implements compact summaries/quiet output, explicit OSV failures and versioned batches, cached offline reads, safer experiments and scaffolding, and isolated regression tests. See [architecture](architecture.md), [comparison](comparison.md), and [output contracts](output-contract.md). Full SBOMs and uniform three-state governance evidence remain outside this increment.

1. Add `--version` and version metadata.
2. Add a small troubleshooting guide under `docs/`.
3. Improve SBOM manifest parsing for Python project files.
4. Add an HTML report prototype behind `--format html`.
5. Revisit packaging once CLI usage justifies it.

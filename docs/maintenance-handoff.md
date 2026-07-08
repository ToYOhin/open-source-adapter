# Open Source Adapter Maintenance Handoff

Last updated: 2026-07-08

Use this file as the durable starting point for future maintenance sessions. It is intentionally operational rather than historical.

## Current State

- GitHub repo: `https://github.com/ToYOhin/open-source-adapter`
- Visibility: public
- Default branch: `master`
- Latest release: `v0.1.1`
- Local test baseline: `python -m pytest tests/ -q` -> `196 passed`
- Local skill mirror, when used on this machine: `%USERPROFILE%\.codex\skills\open-source-adapter`

## Source Of Truth

- `README.md`: public GitHub landing page and quick start.
- `SKILL.md`: Codex skill routing and command reference.
- `prompts/`: intent-specific Codex workflows.
- `scripts/`: CLI implementation.
- `tests/`: regression suite.
- `CHANGELOG.md` and `RELEASE_NOTES.md`: release-facing change summaries.
- `docs/roadmap.md`: public open-source improvement route.
- `docs/new-conversation-prompt.md`: copy/paste prompt for a fresh Codex window.

Keep internal continuation docs under `docs/`. Do not add `ROADMAP.md`, `NEXT_STAGE_PROMPT.md`, `NEXT_CONVERSATION_PROMPT.md`, `PROJECT_REVIEW.md`, or `PROJECT_STRUCTURE.md` back to the repository root unless the user explicitly wants a root-level planning surface again.

## Maintenance Rules

- Keep runtime dependencies standard-library only.
- Preserve `scripts/oss_cli.py` as the recommended unified entrypoint.
- Preserve direct script wrappers such as `oss_eval.py`, `oss_compare.py`, `oss_security.py`, and `oss_score.py`.
- Prefer small, verified changes over broad refactors.
- Add or update tests for behavior changes.
- Keep Windows console encoding in mind.
- Do not overwrite unrelated local changes.
- After repo changes, sync the local skill mirror and verify it separately.

## Verification Checklist

Run these before claiming a change is complete:

```powershell
git status --short
python -m pytest tests/ -q
gh run list --repo ToYOhin/open-source-adapter --limit 3
```

For command-path changes, add a focused smoke test:

```powershell
python scripts\oss_cli.py eval https://github.com/axios/axios --json
python scripts\oss_cli.py compare https://github.com/axios/axios https://github.com/nodejs/undici --format csv --output compare.csv
python scripts\oss_cli.py security batch-osv PyPI requests
```

For mirror sync:

```powershell
cd $env:USERPROFILE\.codex\skills\open-source-adapter
python -m pytest tests/ -q
```

## Release Flow

1. Finish the change on `master`.
2. Run local tests.
3. Push to GitHub.
4. Wait for GitHub Actions to pass.
5. Update `CHANGELOG.md` and `RELEASE_NOTES.md` if the change is release-worthy.
6. Create an annotated tag and push it.
7. Create the GitHub release from the tag.
8. Sync the local Codex skill mirror if this machine is the source of truth.
9. Verify the mirror test suite.

Example:

```powershell
git tag -a v0.1.2 -m "Open Source Adapter v0.1.2"
git push origin v0.1.2
gh release create v0.1.2 --repo ToYOhin/open-source-adapter --title "Open Source Adapter v0.1.2" --notes-file RELEASE_NOTES.md
```

Note: `gh release create` may reject a short SHA as `--target`; tagging first is the safer flow.

## Good Next Tasks

A. Observe CSV usage before adding more export formats.

B. Add `--format html` and `--format sarif` only after CSV is stable.

C. Add small example outputs under `examples/`, such as sample `eval.json` or `compare.csv`, if the README needs more concrete artifacts.

D. Consider packaging only if the tool should become pip-installable; otherwise keep the local skill workflow simple.

E. Continue security hardening around OSV, SBOM, and GitHub security signals without broad architecture changes.

F. Follow `docs/roadmap.md` for open-source packaging, report formats, security depth, and governance work.

## Suggested Skills

- `open-source-adapter`: repository-specific workflow and command map.
- `incremental-implementation`: keep maintenance in small verified slices.
- `gh-fix-ci`: inspect and fix GitHub Actions failures.
- `code-review-and-quality`: review risky changes before release.
- `handoff`: refresh this handoff when a long session ends.
- `verification-before-completion`: require fresh evidence before completion claims.

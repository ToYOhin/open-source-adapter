# open-source-adapter Roadmap

> Current repo state: `v0.1.0` is released, Stage 12.1 CSV compare output is implemented, and the latest verified local test target is `python -m pytest tests/ -q` -> `192 passed`.

---

## Completed

| Stage | Scope | Commit |
|-------|-------|--------|
| Stage 6 | Core scripts, cache, five-dimension scoring | `ba28658` |
| Stage 7 | GitLab adapter, cache hardening, scoring presets, shared CLI helpers | `e544fba` |
| Stage 8 | Added compare test coverage | `e7aaead` |
| Stage 11 | Unified CLI entrypoint with compatible thin wrappers | `298939b` |
| Stage 11.1 | Fixed real CLI and Python 3.11/3.12 CI crashes | `daaeac1` |
| Stage 11.2 | Added score/analyze/security regression coverage | `daaeac1` |
| Stage 9 | Unified the evaluation API layer and removed the old `oss_eval.py` `github_api()` path | `a1aab1b` |
| Stage 10 | Split pure scoring primitives into `scripts/oss_scoring.py` | `0ebb4e9` |
| Finalization | Added community health files, changelog, release notes, and Dependabot config | `242182d` |
| v0.1.0 | First GitHub Release | `242182d` |
| Stage 12.1 | Documented JSON consumption and added `oss_compare.py --format csv` | `bbc13a2` |

---

## Release Checklist: v0.1.0

- [x] Keep runtime standard-library only.
- [x] Keep thin wrapper entrypoints compatible.
- [x] Split scoring primitives out of `oss_eval.py`.
- [x] Add `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`.
- [x] Add issue templates and PR template.
- [x] Add `CHANGELOG.md` and `RELEASE_NOTES.md`.
- [x] Add Dependabot for GitHub Actions.
- [x] Push final release commit.
- [x] Confirm latest GitHub Actions run is green.
- [x] Create and push tag `v0.1.0`.
- [x] Create GitHub Release from `RELEASE_NOTES.md`.
- [x] Sync to `C:\Users\HP\.codex\skills\open-source-adapter`.

---

## Future Work

### Stage 12.1: Prompt JSON Integration and CSV Export

Status: completed, pushed, and verified in CI.

Scope:
- Update `prompts/01-evaluate.md` to explain how to consume `oss_eval.py --json` and `oss_compare.py --json`.
- Add `--format csv` to `oss_compare.py`.
- Keep HTML and SARIF out of this slice.

Verification:

```powershell
python scripts\oss_compare.py --from-file urls.txt --format csv --output compare.csv
```

CSV observation: one real GitHub comparison run completed successfully through both `oss_cli.py compare --format csv` and direct `oss_compare.py --format csv`; keep HTML/SARIF deferred until CSV has more usage.

### Stage 12.2: Additional Report Export Formats

Scope:
- Add `--format html|sarif` to `oss_compare.py` only after CSV is stable.
- Keep implementation standard-library only.

Verification:

```powershell
python scripts\oss_compare.py --from-file urls.txt --format html --output compare.html
python scripts\oss_compare.py --from-file urls.txt --format sarif --output compare.sarif
```

### Packaging Track

Only start this if the project should become a pip-installable CLI:

- Add `pyproject.toml`.
- Decide package name and console scripts.
- Add packaging tests.

---

## Constraints

- Keep the project standard-library only at runtime.
- Preserve GitHub behavior and CLI compatibility.
- Keep all existing tests passing.
- Prefer small, verified changes over broad rewrites.
- Do not overwrite unrelated user changes.

## Release Evidence

```powershell
gh run view 28631393702 --repo ToYOhin/open-source-adapter --json status,conclusion
gh release view v0.1.0 --repo ToYOhin/open-source-adapter
```

# open-source-adapter Roadmap

> Current repo state: Stage 10 and v0.1.0 release preparation are implemented locally.
> Latest local verification target: `python -m pytest tests/ -q` -> `189 passed`.
> GitHub Actions must be checked against the latest `master` run after push.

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
| Finalization | Added community health files, changelog, release notes, and Dependabot config | pending release commit |

---

## Release Checklist: v0.1.0

- [x] Keep runtime standard-library only.
- [x] Keep thin wrapper entrypoints compatible.
- [x] Split scoring primitives out of `oss_eval.py`.
- [x] Add `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`.
- [x] Add issue templates and PR template.
- [x] Add `CHANGELOG.md` and `RELEASE_NOTES.md`.
- [x] Add Dependabot for GitHub Actions.
- [ ] Push final release commit.
- [ ] Confirm latest GitHub Actions run is green.
- [ ] Create and push tag `v0.1.0`.
- [ ] Create GitHub Release from `RELEASE_NOTES.md`.
- [ ] Sync to `C:\Users\HP\.codex\skills\open-source-adapter`.

---

## Future Work

### Stage 12: Prompt JSON Integration and Report Export

Scope:
- Update `prompts/01-evaluate.md` to explain how to consume `oss_eval.py --json` and `oss_compare.py --json`.
- Add `--format html|csv|sarif` to `oss_compare.py`.
- Keep implementation standard-library only.

Verification:

```powershell
python scripts\oss_compare.py --from-file urls.txt --format csv --output compare.csv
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

## Release Commands

```powershell
cd H:\codex-output\open-source-adapter-tmp
python -m pytest tests/ -q
git status --short
git push origin master
gh run list --repo ToYOhin/open-source-adapter --limit 3
gh run watch <RUN_ID> --repo ToYOhin/open-source-adapter --exit-status
git tag v0.1.0
git push origin v0.1.0
gh release create v0.1.0 --repo ToYOhin/open-source-adapter --title "Open Source Adapter v0.1.0" --notes-file RELEASE_NOTES.md
```

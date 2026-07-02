# open-source-adapter Roadmap

> Current repo state: Stage 9 is implemented and locally verified with `python -m pytest tests/ -q` -> `176 passed`.
> GitHub Actions status should be checked against the latest `master` run after each push.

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
| Stage 9 | Unified the evaluation API layer and removed the old `oss_eval.py` `github_api()` path | latest `master` |

---

## Next Stages

### Stage 10: Split Scoring Module

Goal: reduce `oss_eval.py` complexity without changing public behavior.

Scope:
- Create `scripts/oss_scoring.py`.
- Move pure scoring constants/functions:
  - `GRADE_THRESHOLDS`
  - `calc_grade`
  - `score_license`
  - `score_activity`
  - `score_community`
  - `score_governance`
  - `score_risk`
- Keep compatibility for imports that currently come from `oss_eval.py`.
- Update `oss_score.py` imports where appropriate.
- Keep the Stage 9 adapter-only tests green.

Expected artifacts:
- `scripts/oss_scoring.py`
- `oss_eval.py` below 500 lines if practical

Verification:

```powershell
python -m pytest tests/ -q
python scripts\oss_eval.py https://github.com/axios/axios --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
```

---

### Stage 12: Prompt JSON Integration and Report Export

Scope:
- Update `prompts/01-evaluate.md` to explain how to consume `oss_eval.py --json` and `oss_compare.py --json`.
- Add `--format html|csv|sarif` to `oss_compare.py`.
- Keep implementation standard-library only.

Verification:

```powershell
python scripts\oss_compare.py --from-file urls.txt --format csv --output compare.csv
```

---

## Constraints

- Keep the project standard-library only.
- Preserve GitHub behavior and CLI compatibility.
- Keep all existing tests passing.
- Prefer small, verified changes over broad rewrites.
- Do not overwrite unrelated user changes.

## Release Checklist

```powershell
cd H:\codex-output\open-source-adapter-tmp
python -m pytest tests/ -q
git status --short
git add -A
git commit -m "MSG_PLACEHOLDER"
git push origin master
gh run list --repo ToYOhin/open-source-adapter --limit 3
```

Sync to the local Codex skill mirror after the pushed Actions run is green:

```powershell
Copy-Item -Recurse -Force scripts\* C:\Users\HP\.codex\skills\open-source-adapter\scripts\
Copy-Item -Recurse -Force tests\* C:\Users\HP\.codex\skills\open-source-adapter\tests\
Copy-Item -Recurse -Force prompts\* C:\Users\HP\.codex\skills\open-source-adapter\prompts\
Copy-Item -Force SKILL.md C:\Users\HP\.codex\skills\open-source-adapter\SKILL.md
Copy-Item -Force README.md C:\Users\HP\.codex\skills\open-source-adapter\README.md
Copy-Item -Force PROJECT_REVIEW.md C:\Users\HP\.codex\skills\open-source-adapter\PROJECT_REVIEW.md
Copy-Item -Force NEXT_STAGE_PROMPT.md C:\Users\HP\.codex\skills\open-source-adapter\NEXT_STAGE_PROMPT.md
Copy-Item -Force PROJECT_STRUCTURE.md C:\Users\HP\.codex\skills\open-source-adapter\PROJECT_STRUCTURE.md
Copy-Item -Force ROADMAP.md C:\Users\HP\.codex\skills\open-source-adapter\ROADMAP.md
Copy-Item -Force NEXT_CONVERSATION_PROMPT.md C:\Users\HP\.codex\skills\open-source-adapter\NEXT_CONVERSATION_PROMPT.md
```

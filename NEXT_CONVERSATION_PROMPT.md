# open-source-adapter Next Conversation Prompt

Take over this repository:

```text
H:\codex-output\open-source-adapter-tmp
```

Remote:

```text
https://github.com/ToYOhin/open-source-adapter
```

Current state:
- Stage 9 is complete.
- Local tests: `python -m pytest tests/ -q` -> `176 passed`.
- `scripts/oss_eval.py` no longer contains the legacy `github_api()` helper.
- Evaluation data now flows through `scripts/oss_platform.py` adapters.
- `scripts/oss_eval.py` is currently 563 lines.
- Local skill mirror: `C:\Users\HP\.codex\skills\open-source-adapter`.

Next target: Stage 10.

Goal:
- Split pure scoring logic out of `oss_eval.py` into `scripts/oss_scoring.py`.
- Keep public imports from `oss_eval.py` compatible, using re-exports if needed.
- Update `oss_score.py` to import scoring logic from the new module where sensible.
- Avoid report-export or prompt-JSON expansion; that belongs to Stage 12.

Suggested scope:
1. Create `scripts/oss_scoring.py`.
2. Move:
   - `GRADE_THRESHOLDS`
   - `calc_grade`
   - `score_license`
   - `score_activity`
   - `score_community`
   - `score_governance`
   - `score_risk`
3. Preserve existing behavior and tests.
4. Keep the Stage 9 adapter-only guard tests green.

Verification:

```powershell
cd H:\codex-output\open-source-adapter-tmp
python -m pytest tests/ -q
python scripts\oss_eval.py https://github.com/axios/axios --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
```

When complete:
- Commit and push to `master`.
- Confirm the latest GitHub Actions run is green.
- Sync the repo to `C:\Users\HP\.codex\skills\open-source-adapter`.

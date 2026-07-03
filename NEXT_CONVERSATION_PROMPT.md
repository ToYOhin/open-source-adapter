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
- Stage 10 is complete.
- Release target is `v0.1.0`.
- Local tests: `python -m pytest tests/ -q` -> `189 passed`.
- `scripts/oss_scoring.py` contains `ScoreDimension`, `GRADE_THRESHOLDS`, `calc_grade`, `days_since`, and five `score_*` functions.
- `scripts/oss_eval.py` keeps compatibility re-exports and is about 333 lines.
- Community health files and release notes are present.
- Local skill mirror: `C:\Users\HP\.codex\skills\open-source-adapter`.

If release has not been completed yet:
1. Push final commit to `master`.
2. Wait for GitHub Actions to pass.
3. Tag `v0.1.0`.
4. Create the GitHub Release using `RELEASE_NOTES.md`.
5. Sync and verify the local skill mirror.

If release is already complete:
- Treat the repo as v0.1.0 baseline.
- Next optional track is Stage 12: JSON prompt integration and report export formats.
- Packaging is a separate track; do not add `pyproject.toml` unless explicitly requested.

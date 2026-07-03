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
- `v0.1.0` has been released.
- Release URL: `https://github.com/ToYOhin/open-source-adapter/releases/tag/v0.1.0`
- Stage 10 is complete.
- Local tests: `python -m pytest tests/ -q` -> `189 passed`.
- Latest release CI run `28631393702` succeeded on Python 3.11 / 3.12 / 3.14.
- GitHub community health is 100.
- `scripts/oss_scoring.py` contains `ScoreDimension`, `GRADE_THRESHOLDS`, `calc_grade`, `days_since`, and five `score_*` functions.
- `scripts/oss_eval.py` keeps compatibility re-exports and is about 333 lines.
- Local skill mirror: `C:\Users\HP\.codex\skills\open-source-adapter`.

Next recommended work:
- Sync/verify the local skill mirror if not already done in the current session.
- Otherwise treat this as a stable v0.1.0 baseline.
- Optional next development stage is Stage 12: JSON prompt integration and report export formats.
- Packaging is a separate track; do not add `pyproject.toml` unless explicitly requested.

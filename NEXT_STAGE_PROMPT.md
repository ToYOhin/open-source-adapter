# open-source-adapter Post-v0.1.0 Handoff Prompt

Take over this repository:

```text
H:\codex-output\open-source-adapter-tmp
```

Remote:

```text
https://github.com/ToYOhin/open-source-adapter
```

Current state:
- `v0.1.0` GitHub Release exists.
- Release URL: `https://github.com/ToYOhin/open-source-adapter/releases/tag/v0.1.0`
- Stage 10 is complete.
- `scripts/oss_scoring.py` owns scoring primitives.
- `scripts/oss_eval.py` re-exports scoring symbols for compatibility and is about 333 lines.
- Local test baseline: `python -m pytest tests/ -q` -> `189 passed`.
- Latest release CI run: `28631393702` -> success on Python 3.11 / 3.12 / 3.14.
- GitHub community profile health reached 100 after adding community files.
- Local skill mirror path: `C:\Users\HP\.codex\skills\open-source-adapter`.

Immediate maintenance goal:
1. Confirm the local skill mirror is synced with current `master`.
2. Run `python -m pytest tests/ -q` from the installed skill mirror.
3. Treat `v0.1.0` as the stable baseline.

Future optional tracks:
- Stage 12: JSON prompt integration and CSV/HTML/SARIF report export.
- Packaging track: add `pyproject.toml` only if pip installation becomes a real goal.

Verification commands:

```powershell
cd H:\codex-output\open-source-adapter-tmp
python -m pytest tests/ -q
python scripts\oss_cli.py eval https://github.com/axios/axios --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
python scripts\oss_cli.py security batch-osv PyPI requests
gh release view v0.1.0 --repo ToYOhin/open-source-adapter
```

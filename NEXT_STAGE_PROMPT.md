# open-source-adapter v0.1.0 Release Handoff Prompt

Take over this repository:

```text
H:\codex-output\open-source-adapter-tmp
```

Remote:

```text
https://github.com/ToYOhin/open-source-adapter
```

Current state:
- Stage 10 is implemented.
- `scripts/oss_scoring.py` owns scoring primitives.
- `scripts/oss_eval.py` re-exports scoring symbols for compatibility and is down to about 333 lines.
- Release health files are present: `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, issue templates, PR template, Dependabot, `CHANGELOG.md`, `RELEASE_NOTES.md`.
- Local test baseline: `python -m pytest tests/ -q` -> `189 passed`.
- Local skill mirror path: `C:\Users\HP\.codex\skills\open-source-adapter`.

Immediate goal:
1. Confirm the final release commit is pushed.
2. Confirm GitHub Actions is green on Python 3.11 / 3.12 / 3.14.
3. Create tag `v0.1.0`.
4. Create the GitHub Release from `RELEASE_NOTES.md`.
5. Sync the repo into the local skill mirror and verify hashes/tests.

Verification commands:

```powershell
cd H:\codex-output\open-source-adapter-tmp
python -m pytest tests/ -q
python scripts\oss_cli.py eval https://github.com/axios/axios --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
python scripts\oss_cli.py security batch-osv PyPI requests
gh run list --repo ToYOhin/open-source-adapter --limit 3
```

After `v0.1.0`:
- Do not expand report formats unless starting Stage 12.
- Do not add packaging unless starting the packaging track.
- Keep runtime dependencies standard-library only.

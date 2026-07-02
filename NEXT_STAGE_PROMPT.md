# open-source-adapter Stage 11.1/11.2 Handoff Prompt

## Current State (Verified Locally)

- **Repo**: `H:\codex-output\open-source-adapter-tmp`
- **Remote**: `https://github.com/ToYOhin/open-source-adapter` (PRIVATE)
- **Base commit before this stage**: `298939b` (`origin/master`)
- **Local tests**: `python -m pytest tests/ -q` -> `170 passed`
- **Local Python**: 3.14.2
- **Known CI failure before this stage**: GitHub Actions failed on Python 3.11/3.12 because `scripts/oss_security.py` used `Any` without importing it.

## What Stage 11.1 Fixed

- `scripts/oss_security.py`
  - Import `Any` for Python 3.11/3.12 compatibility.
  - Import `resolve_token` so `security github <owner>/<repo>` no longer raises `NameError`.
  - Add safe report printing so emoji output does not crash on Windows GBK consoles.

- `scripts/oss_score.py`
  - Add `--preset default|enterprise|startup`.
  - Fix `args.preset` crash.
  - Remove duplicate stdout/file output path.

- `scripts/oss_analyze.py`
  - Add `offline` parameter to `analyze()` so `--offline` CLI path works.

## What Stage 11.2 Added

- `tests/test_oss_security.py`
  - Covers GitHub command token resolution.
  - Covers GBK-safe batch OSV report output.

- `tests/test_oss_score.py`
  - Covers `--preset enterprise` through real `main()` with `--from-eval`.

- `tests/test_oss_analyze.py`
  - Covers `--offline --json` through real `main()` with a fake adapter.

## Verified Commands

Run these from the repo root:

```powershell
cd H:\codex-output\open-source-adapter-tmp
python -m pytest tests/ -q
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
python scripts\oss_cli.py analyze https://github.com/axios/axios --json
python scripts\oss_cli.py security batch-osv PyPI requests
$env:GITHUB_TOKEN = (gh auth token); python scripts\oss_cli.py security github ToYOhin/open-source-adapter
```

Expected:

- `pytest`: `170 passed`
- `score`: JSON output, no `args.preset` crash
- `analyze`: JSON output, no `offline` TypeError
- `batch-osv`: report output, no GBK `UnicodeEncodeError`
- `security github`: report output, no `resolve_token` NameError

## Next Step: Stage 11.3

1. Commit and push Stage 11.1/11.2.
2. Confirm GitHub Actions `OSS Audit` is green on Python 3.11 / 3.12 / 3.14.
3. Sync updated repo files into `C:\Users\HP\.codex\skills\open-source-adapter`.
4. Compare key file hashes between repo and installed skill mirror.

Suggested commands:

```powershell
git status --short
git add scripts tests README.md ROADMAP.md NEXT_STAGE_PROMPT.md
git commit -m "fix: stabilize OSS adapter CLI and CI"
git push origin master

gh run list --repo ToYOhin/open-source-adapter --limit 3
gh run view <RUN_ID> --repo ToYOhin/open-source-adapter --json status,conclusion,jobs
```

## After CI Is Green

Continue with Stage 9:

- Route `oss_eval.py` fully through `oss_platform` adapters.
- Remove the old `github_api()` function from `oss_eval.py`.
- Keep GitHub behavior backward compatible.
- Verify GitHub and GitLab examples still work.

Do not start Stage 9 until Stage 11.3 is fully green and the local skill mirror is synced.

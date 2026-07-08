# Contributing

Thanks for helping improve Open Source Adapter.

This project is intentionally small: a Codex skill plus standard-library Python scripts. Keep changes focused, easy to review, and verified with real commands.

## Local Setup

```powershell
git clone https://github.com/ToYOhin/open-source-adapter.git
cd open-source-adapter
python -m pytest tests/ -q
```

No runtime third-party dependency is required. `pytest` is only needed for tests.

## Development Rules

- Keep the scripts standard-library only unless a future release explicitly changes that policy.
- Preserve existing CLI behavior and thin wrapper entrypoints.
- Add or update regression tests for behavior changes.
- Prefer small, readable changes over broad rewrites.
- Avoid overwriting unrelated local changes.
- Keep Windows console behavior in mind, especially encoding.

## Pull Request Checklist

- [ ] `python -m pytest tests/ -q`
- [ ] Relevant CLI smoke test has been run when a command path changes.
- [ ] README/CHANGELOG/RELEASE_NOTES are updated if the user-facing state changes.
- [ ] No secrets, tokens, cache files, or generated temp files are committed.

## Useful Smoke Tests

```powershell
python scripts\oss_cli.py eval https://github.com/axios/axios --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
python scripts\oss_cli.py analyze https://github.com/axios/axios --json
python scripts\oss_cli.py security batch-osv PyPI requests
```

## Release Flow

1. Keep `master` green.
2. Update `CHANGELOG.md` and `RELEASE_NOTES.md`.
3. Tag the release, for example `v0.1.1`.
4. Create the GitHub release from the tagged commit.
5. Sync the local Codex skill mirror if this machine is the source of truth.

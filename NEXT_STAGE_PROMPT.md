# open-source-adapter Stage 6 Handoff

## Current State (Verified)

- **Git repo**: `H:\codex-output\open-source-adapter-tmp` (master, 1 commit ahead of origin)
- **Remote**: https://github.com/ToYOhin/open-source-adapter
- **Tests**: 96 passed (`python -m pytest tests/ -v`)
- **P5 v2 scripts**: `oss_eval.py`, `oss_score.py`, `oss_compare.py`, `oss_security.py`, `oss_quickstart.py`, `oss_integrate.py`, `oss_analyze.py`, `oss_cache.py`
- **Local skill**: `C:\Users\HP\.codex\skills\open-source-adapter\` (sync from git repo after each commit)

## Stage 6 Goals

1. **Model descoping optimization**: Split SKILL.md into structured prompt templates so the model spends fewer tokens parsing the full doc on every invocation.
2. **CI/CD integration**: Add a GitHub Actions workflow that auto-runs `oss_eval.py` + `oss_security.py` on PRs.

## Task 1: Split SKILL.md into Prompt Templates

### Why
SKILL.md is ~450 lines. Models load the whole file even when the user only wants to run `oss_eval.py`. Splitting reduces per-invocation token usage and lets the model focus on the relevant script.

### Plan
1. Create `prompts/` directory with one `.md` per major workflow:
   - `prompts/01-evaluate.md` — project assessment with `oss_eval.py` + `oss_score.py` + `oss_compare.py`
   - `prompts/02-security.md` — CVE scan + SBOM + GitHub security posture with `oss_security.py`
   - `prompts/03-analyze.md` — README/CHANGELOG extraction + maintenance status with `oss_analyze.py`
   - `prompts/04-integrate.md` — quickstart + adapter generation with `oss_quickstart.py` + `oss_integrate.py`
   - `prompts/05-maintain.md` — version strategy, upgrade monitoring, rollback, tech-debt record
2. Rewrite `SKILL.md` to be a thin router (~80 lines):
   - Keep the skill header (name/description/triggers)
   - Keep the high-level principles and forbidden-items list
   - Replace the long per-script sections with links to `prompts/*.md`
   - Keep the auxiliary-script quick-reference table
   - Keep the test run command
3. Update `SKILL.md` to include a "Router" section that tells the model which prompt file to load based on user intent keywords.

### Constraints
- Do NOT delete existing `examples/`, `references/`, or `agents/` content.
- Each prompt file must be self-contained: includes script path, key parameters, and a 1-line usage example.
- Prompt files stay under 150 lines each.
- Write files with `mcp__filesystem__write_file` (UTF-8 safe). Do NOT use PowerShell `Set-Content` for Chinese text.

## Task 2: GitHub Actions CI Workflow

### Plan
1. Create `.github/workflows/oss-audit.yml`:
   - Trigger: `pull_request` (opened, synchronize)
   - Matrix: Python 3.11, 3.12, 3.14
   - Steps:
     - Checkout
     - Install deps (if any; scripts are stdlib-only)
     - Run `python -m pytest tests/ -v`
     - Run `python scripts/oss_eval.py https://github.com/axios/axios --json` (smoke test, no token)
     - Run `python scripts/oss_security.py batch-osv pypi requests` (smoke test)
   - Upload pytest results as artifact
2. Create `.github/workflows/oss-pr-comment.yml` (optional, if time permits):
   - On PR, run `oss_eval.py` against URLs found in PR description (extract with regex)
   - Post results as PR comment via `actions/github-script`

### Constraints
- Workflow must work without `GITHUB_TOKEN` secrets for basic tests (use public API, no auth).
- Cache directory (`~/.cache/oss-eval`) should be persisted via `actions/cache`.
- Keep workflows simple; avoid complex shell scripting.

## Validation Checklist

After each task:
- [ ] `python -m pytest tests/ -v` still passes (96 cases)
- [ ] `python scripts/oss_eval.py https://github.com/axios/axios --json` works
- [ ] `python scripts/oss_analyze.py https://github.com/axios/axios --json` works
- [ ] `python scripts/oss_security.py batch-osv pypi requests` works
- [ ] SKILL.md loads cleanly in a text editor (no encoding issues)

## Sync & Commit

After all changes:
```powershell
cd H:\codex-output\open-source-adapter-tmp
# sync to local skill directory
Copy-Item -Recurse -Force scripts\* C:\Users\HP\.codex\skills\open-source-adapter\scripts\
Copy-Item -Recurse -Force tests\* C:\Users\HP\.codex\skills\open-source-adapter\tests\
Copy-Item -Recurse -Force prompts\* C:\Users\HP\.codex\skills\open-source-adapter\prompts\
Copy-Item -Force SKILL.md C:\Users\HP\.codex\skills\open-source-adapter\SKILL.md
# commit and push
git add -A
git commit -m "feat: split SKILL.md into prompt templates, add GitHub Actions CI"
git push origin master
```

## Key Paths

| Path | Description |
|------|-------------|
| `H:\codex-output\open-source-adapter-tmp\scripts\` | All Python scripts |
| `H:\codex-output\open-source-adapter-tmp\tests\` | pytest test files |
| `H:\codex-output\open-source-adapter-tmp\SKILL.md` | Main skill entrypoint |
| `H:\codex-output\open-source-adapter-tmp\prompts\` | New prompt templates (Task 1) |
| `H:\codex-output\open-source-adapter-tmp\.github\workflows\` | New CI workflows (Task 2) |
| `C:\Users\HP\.codex\skills\open-source-adapter\` | Local skill mirror |

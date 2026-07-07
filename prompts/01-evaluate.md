# Evaluate, Score, and Compare Open-Source Projects

Use this workflow when the user wants to decide whether an open-source project is trustworthy, compare alternatives, or produce an adoption recommendation.

## Core Rule

Evaluate before integrating.

Default dimensions:

| Dimension | Default Weight | Meaning |
|-----------|---------------:|---------|
| License | 15 | license compatibility and manual-review risk |
| Activity | 25 | commit recency, release cadence, issue health |
| Community | 20 | adoption, forks, contributor diversity |
| Governance | 25 | security policy, CI/SAST, branch protection, PR review, dependency update tools, signed commits |
| Risk | 15 | archived state, binary artifacts, missing license, stale maintenance, missing dependency manifests |

## Platform Support

Supported repository URLs:

- GitHub: `https://github.com/owner/repo`
- GitLab.com: `https://gitlab.com/group/project`
- Self-managed GitLab with `--gitlab-url`

GitLab projects may receive a conservative Risk downgrade when the platform does not expose GitHub-style Security Advisories.

## Human-Readable Evaluation

Use Markdown when the user wants to read the result directly:

```powershell
python scripts\oss_cli.py eval https://github.com/axios/axios --output eval.md
python scripts\oss_cli.py compare https://github.com/axios/axios https://github.com/nodejs/undici --recommend --output compare.md
```

Markdown is best for:

- a single adoption memo
- a human decision record
- copy/paste into project docs

## JSON Consumption Contract

Use `--json` or `--format json` when another agent, CI job, or script will consume the result.

```powershell
python scripts\oss_cli.py eval https://github.com/axios/axios --json --output eval.json
python scripts\oss_cli.py compare --from-file urls.txt --format json --output compare.json
```

### `oss_eval.py --json`

The evaluation JSON contains:

- `owner`, `repo`, `url`
- `total_score`: numeric 0-100 score rounded to one decimal
- `grade`: A-F grade
- `dimensions`: list of dimension objects
  - `name`
  - `weight`
  - `raw_score`
  - `weighted`
  - `details`
- `raw_data`: source facts used for scoring
- `concerns`: human-readable risk findings
- `recommendations`: action items

Agent guidance:

- Treat `total_score` and `grade` as summary signals, not as the whole decision.
- Always inspect `concerns` before recommending adoption.
- Use `raw_data.license_spdx`, `raw_data.latest_commit_days_ago`, `raw_data.contributor_count`, and governance booleans for precise reasoning.
- If `grade` is `D`, `E`, or `F`, recommend manual review or alternatives unless the user gives a strong reason.
- If `concerns` includes archived, unmaintained, strong copyleft, missing license, or binary artifact warnings, surface those explicitly.

### `oss_compare.py --json` / `--format json`

The comparison JSON contains:

- `weights`
- `count`
- `ranking`: ordered project list
  - `rank`
  - `owner`
  - `repo`
  - `url`
  - `total_score`
  - `grade`
  - `dimensions`
  - `concerns`
- `recommendations`: optional recommendation objects when `--recommend` is used

Agent guidance:

- Use `ranking[0]` as the initial best candidate, then check its `concerns`.
- Compare dimension-level tradeoffs when scores are close.
- When `--recommend` is used, explain why each recommendation matters rather than copying the JSON verbatim.
- If all projects have serious concerns, say that none are clean picks.

## CSV Consumption Contract

Use CSV when the output is meant for spreadsheets, BI tools, or simple batch post-processing:

```powershell
python scripts\oss_cli.py compare --from-file urls.txt --format csv --output compare.csv
```

CSV output has one row per project after ranking.

Columns:

- `rank`
- `owner`
- `repo`
- `url`
- `total_score`
- `grade`
- `license`
- `activity`
- `community`
- `governance`
- `risk`
- `concern_count`
- `concerns`

CSV guidance:

- Use CSV for tabular comparison and filtering.
- Use JSON when an agent needs nested dimension details or recommendation objects.
- Do not use CSV when the next step needs full `details` arrays; use JSON instead.

## Scoring Presets

Use `oss_score.py` when the user wants a different adoption profile:

```powershell
python scripts\oss_cli.py score https://github.com/axios/axios --preset enterprise --json
python scripts\oss_cli.py score https://github.com/axios/axios --preset startup --json
python scripts\oss_cli.py score https://github.com/axios/axios --weights "Governance:35,Risk:25,Activity:15"
```

Preset intent:

| Preset | Intent |
|--------|--------|
| `default` | general-purpose adoption |
| `enterprise` | governance and risk weighted higher |
| `startup` | activity and community weighted higher |

## Red Flags To Surface

- strong copyleft license in a distribution-sensitive project
- missing or undetected license
- archived repository
- latest commit older than 365 days
- single-contributor bus factor
- no `SECURITY.md`
- no dependency update automation
- release contains binary artifacts
- GitLab metadata gaps that require manual review

## Decision Output Pattern

When answering the user, keep the recommendation concise:

1. State the best candidate or say there is no clean pick.
2. Give the score/grade and the top 2-3 reasons.
3. Name the material risks.
4. Recommend the next verification step, such as CVE scan, quickstart smoke test, or adapter generation.

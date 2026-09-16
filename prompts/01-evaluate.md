# Evaluate and compare

For an adoption decision, check required capabilities, stack compatibility, and intended use before ranking. For a quick suitability question, read only relevant source sections; scoring is optional.

## Commands

PowerShell examples; resolve `$cli` as described in SKILL.md and use task-specific URLs and output paths.

```powershell
python -B $cli eval $url --summary --output $reportPath
if ($LASTEXITCODE -ne 0) { throw "Evaluation failed; inspect stderr" }
```

For several candidates, use one `compare` run instead of a full evaluation workflow per candidate:

```powershell
python -B $cli compare $urlA $urlB --format csv --output $comparisonPath --quiet
```

For reweighting only, use stored dimensions and requested weights; skip suitability checks and source refresh. This command reads local JSON without calling repository adapters:

```powershell
python -B $cli score --from-eval $reportPath --preset enterprise --summary
if ($LASTEXITCODE -ne 0) { throw "Reweighting failed; inspect stderr" }
```

Compare scores at the same precision. Copied concerns/recommendations may reflect the old grade; do not present them as newly validated.

Use the full JSON, not a summary, for reweighting. Inspect exit status and stderr before consuming a file; an old file may survive a failed run. Incomplete batches exit nonzero and retain failed URLs. Use `--help` for options.

## Interpret an adoption comparison

- Read `concerns` first, then selected `dimensions` or `raw_data` fields when they change the decision. Do not paste entire JSON into context.
- Scores are heuristics over License, Activity, Community, Governance, and Risk. Popularity or the highest score does not establish fit; missing governance metadata may reflect API access limits.
- An undetected license requires the actual license/source; see [license checks](../references/license-cheatsheet.md).
- `--offline` never fetches and can use expired cache; identify that evidence as historical. GitLab governance remains incomplete, and default CI detection covers `.gitlab-ci.yml`, not external configurations.
- For rate limits or unavailable sources, preserve successful results and mark gaps. Retry when access or inputs change.

Return the best fit or explain why none is supported, with the evidence that determines the choice. Installation and integration are separate tasks unless already requested.

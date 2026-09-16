---
name: open-source-adapter
description: Evaluate or compare open-source dependencies, check adoption risks, or plan upgrades. Excludes routine use of an already approved dependency.
---

# Open Source Adapter

Support the user's adoption decision or requested integration. If supplied content already answers a narrow question, answer directly without loading another file or running a helper.

Source: [ToYOhin/open-source-adapter](https://github.com/ToYOhin/open-source-adapter). Preserve its [MIT license](LICENSE) and contributor attribution.

## Load only the relevant workflow

| Task | Read when needed |
|---|---|
| Suitability, scoring, alternatives | [Evaluate](prompts/01-evaluate.md) |
| Vulnerabilities, security, dependency inventory | [Security](prompts/02-security.md) |
| README, changelog, maintenance | [Analyze](prompts/03-analyze.md) |
| Install, experiment, integrate | [Integrate](prompts/04-integrate.md) |
| Upgrade, replace, roll back | [Maintain](prompts/05-maintain.md) |

These are independent modes. Read a mode before using its helpers for their current limitations; do not load all prompts, references, examples, or scripts.

## Evidence and efficiency

- Reuse known requirements, stack, locked version, and evidence. Prefer a focused source lookup when sufficient; CLI scoring is optional.
- Resolve `scripts/oss_cli.py` from this skill's directory. In examples, `$cli` means that absolute path; other variables come from the task. Check a subcommand's `--help` for uncertain options.
- Fetch facts once; reuse saved JSON for reweighting. Refresh changed or time-sensitive facts needed for the decision; identify cached evidence.
- Keep full reports on disk. `eval` / `score --summary --output` prints compact JSON while saving full evidence. Use `--quiet --output` on eval/score/compare/analyze for file-only reports; retain stderr and exit status.
- Compare requirement fit before scores. State source/version/date and material evidence gaps; missing data is unknown, and a health score is not a security verdict.

## Complete the requested scope

Use the session's authorization; these workflows add no approval gates. A comparison alone does not request installation. Continue an authorized integration through the smallest meaningful validation and project-required checks.

Add an adapter only for a useful boundary. Read [integration choices](references/integration-patterns.md) or [license checks](references/license-cheatsheet.md) only when that decision needs them.

Report the conclusion, decisive evidence, material risks, and actual verification. Stop when the requested decision or implementation is complete; do not automatically start another mode.

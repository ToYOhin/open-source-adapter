# Bounded integration

Use the project's package manager, manifest, lockfile, and authorized scope. Choose the smallest experiment that exercises the required API or behavior. Preserve source/version and applicable license notices.

Read [integration choices](../references/integration-patterns.md) only for a packaging, adapter, patch, or vendoring decision.

## Installation

Prefer an explicit isolated environment and a pinned candidate version for experiments. Confirm the interpreter/package-manager path before installation; a temporary working directory alone does not isolate execution.

`quickstart pip` stops if environment creation or its pip probe fails. Failed working directories remain available for diagnosis. `--no-venv` explicitly installs into the current interpreter environment; use it only when that is the intended scope, not as a timeout workaround.

## Optional scaffolding

```powershell
python $cli integrate --project $scratchPath --language ts --package $package --adapter-name $adapterName
```

The generator refuses existing files unless `--force` is explicit, and rejects unsafe output paths. Prefer a scratch output and adapt only what is useful. For Go, `--package` is the local Go package identifier, not an import path. Generation is not proof of working integration.

## Verification

Exercise the affected behavior and complete applicable project checks. A successful import alone may not prove the required API works. Reinstallation, full builds, and extra tests need a reason; do not delete working dependencies just to validate a small change.

Report changed behavior, actual checks, and remaining gaps. Use existing project decision records when a durable adoption note is useful.

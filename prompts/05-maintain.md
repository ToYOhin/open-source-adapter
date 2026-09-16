# Upgrade, replacement, rollback

Start with the installed/locked version and target version, not a fresh survey of every dependency. Read the intervening release notes for changes affecting this project's usage.

Reuse prior adoption evidence; refresh relevant compatibility, license, vulnerability, or maintenance facts that may have changed. Re-score only if the selection criteria changed.

Preserve the package manager and versioning conventions. Update affected call sites and lockfiles, then verify the changed behavior plus project-required checks. Retain successful evidence when its inputs are unchanged.

Choose a rollback appropriate to the change: restore the prior dependency/lockfile and code, or prepare a data migration rollback if needed. Feature flags are useful only when the architecture warrants them.

Update the project's existing dependency or decision record where useful. Do not add monitoring services, automatic merges, new documentation systems, or periodic work unless requested.

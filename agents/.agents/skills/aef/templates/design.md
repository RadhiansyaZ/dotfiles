# {title}

## System Architecture

<!-- The components and how they fit together. Add a diagram when it helps. -->

## Components and Responsibilities

<!-- For each component: what it owns and what it does not own. -->

## Interfaces

<!-- One heading per interface, such as "### I1: Export endpoint". State inputs, outputs, errors, and guarantees. Write "None" when the work has no interface. -->

## Dependencies

<!-- Internal and external, with versions where they matter, or "None". -->

## Discovery Record

<!-- One row per need. Write "Nothing exists" when that is the finding. -->

| Need | Existing thing to build on |
|---|---|

## Data Flow

<!-- Where data enters, changes, is stored, and is validated, or "None". -->

## Tradeoffs Considered and Rejected

| Option | Rejected because |
|---|---|

## Deployment Considerations

<!-- Migrations, rollback, configuration, and feature flags, or "None". -->

## Change Boundary

<!-- Files the build may change. One path per row, from the repository root. "*" stays inside one folder, "**" crosses folders, and a folder name means everything below it. -->

| Path | Reason |
|---|---|

## Build Order

<!-- One reviewable unit of work per step. IDs: S1, S2. Covers: interface IDs, or "-". Depends on: earlier step IDs, or "-". -->

| Step | Work | Covers | Depends on |
|---|---|---|---|

## Acceptance Checks

<!-- Commands that exit with 0 when the result is correct. IDs: C1, C2. Step: a step ID, or "all" to run with every step. Write "|" inside a command as "\|". -->

| Check | Step | Covers | Command |
|---|---|---|---|

## Open Questions

<!-- Must be "None" before review, because an unattended build cannot ask. -->

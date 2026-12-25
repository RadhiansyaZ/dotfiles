# {title}

## System Architecture

<!-- A Mermaid flowchart: the components, who or what calls them, and what each arrow carries. Below it, write only what the diagram cannot show. -->

## Components and Responsibilities

<!-- One row per component in the flowchart. -->

| Component | Owns | Does not own |
|---|---|---|

## Data Model

<!-- A Mermaid erDiagram (stored data) or classDiagram (data in memory or in messages): fields, types, keys, and relationships. Write "None: " and the reason when the work adds, changes, and passes no structured data. -->

## State Machines

<!-- One heading per thing that changes state, such as "### M1: ORDER.status", with a Mermaid stateDiagram-v2 that has every state and names every event. Below it, state what happens on an event that has no arrow. Include state that no field names, such as a combination of flags or dates. Write "None: " and the reason when nothing changes state. -->

## Interfaces

<!-- One heading per interface, such as "### I1: Export endpoint". State inputs, outputs, errors, and guarantees. Write "None" when the work has no interface. -->

## Dependencies

<!-- Internal and external, with versions where they matter, or "None". -->

## Discovery Record

<!-- One row per need. Write "Nothing exists" when that is the finding. -->

| Need | Existing thing to build on |
|---|---|

## Data Flow

<!-- Mermaid sequenceDiagrams that together show every interface, with the interface ID in the message label, such as "Client->>API: I1 POST /exports". Show failures with alt and else. Write "None: " and the reason only when there are no interfaces. -->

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

<!-- One reviewable unit of work per step. IDs: S1, S2. Covers: interface and state machine IDs, or "-". Depends on: earlier step IDs, or "-". -->

| Step | Work | Covers | Depends on |
|---|---|---|---|

## Acceptance Checks

<!-- Commands that exit with 0 when the result is correct. IDs: C1, C2. Step: a step ID, or "all" to run with every step. Write "|" inside a command as "\|". -->

| Check | Step | Covers | Command |
|---|---|---|---|

## Open Questions

<!-- Must be "None" before review, because an unattended build cannot ask. -->

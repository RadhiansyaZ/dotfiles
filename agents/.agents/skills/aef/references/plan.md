# Plan: write the Design Doc

Turn an approved RFC into a design that someone else can build without asking questions. An unattended build will do exactly that.

## Discovery

Read the approved RFC in full. Then look through the repository's context files and code for what the design can build on: systems, interfaces, flows, helpers, and patterns.

Fill in the Discovery Record with one row per need: the existing thing to build on, or the finding that nothing exists. Both are results. A need missing from the table was never examined, and the build will have to guess. If the context files look stale or are absent, tell the engineer.

## Sourcing rule

Apply this to each design choice, in order:

1. Already in this codebase or system: build on it
2. The standard library covers it: use it
3. A native platform feature covers it: use it
4. An installed dependency solves it: use it
5. One component rather than several
6. The minimum that satisfies the RFC's constraints

Record what you reject here under Tradeoffs Considered and Rejected.

## Interview

1. What is the architecture? Components and their responsibilities.
2. What are the interfaces? Inputs, outputs, contracts, guarantees, and behaviour on failure.
3. What does this depend on, internally and externally?
4. What data does it hold and pass on? Entities, fields, keys, and relationships.
5. In what order do the parts call each other, on success and on each failure? What changes state, which events cause it, and what happens on an event that is not allowed?
6. What did you consider and reject, and why?
7. What breaks in deployment? Migrations, rollback, config, feature flags.
8. What is still unresolved?

Question 6 is required. State which RFC constraint each decision serves. If it serves none, tell the engineer: either the RFC has a gap or the design has an extra part.

## Show structure and flow as diagrams

Draw relationships, order, and states. Prose hides missing links, and a diagram shows them. Read [diagrams.md](diagrams.md) before you write the sections below. Write each diagram inline as Mermaid in `DESIGN.md`.

| Section | Diagram | Rule in `aef lint` |
|---|---|---|
| System Architecture | `flowchart` | Required |
| Data Model | `erDiagram` or `classDiagram` | Required, or `None: ` and the reason |
| Data Flow | `sequenceDiagram` | Every interface ID appears in one. `None: ` and the reason only when there are no interfaces |
| State Machines | `stateDiagram-v2` | Required for each thing that changes state, or `None: ` and the reason |

Text explains what a diagram cannot show: exact formats, limits, and reasons. Do not repeat the diagram in words, because the two will drift apart.

## Leave no state machine implicit

State that nobody draws ends up spread over conditions in the code, where no one can see which changes are allowed. Look for it on purpose:

- a field that holds a status, state, stage, or phase
- two or more flags or optional dates that only make sense in some combinations, such as `is_paid` with `cancelled_at`
- a value calculated from other data that decides what is allowed, such as "locked after 5 failed logins"
- retries, approvals, sessions, connections, background jobs, and multi-step screens
- the words "until", "once", "already", "again", "pending", and "expired" in the RFC or the interfaces

Draw each one in State Machines under its own heading: `### M1: ORDER.status`, or a short name when no single field holds the state. Prefer one stored status field over a combination of flags. Below the diagram, write how the state is stored or calculated, and what happens on an event that has no arrow: an error, or no effect.

`aef lint` finds state fields in the data model by name. It cannot find the other forms, so list what you looked at when you write `None: ` and the reason. If a field only looks like a state, such as the state in an address, give it a heading with `None: ` and the reason.

## Sections that the tool reads

- **Interfaces:** one `### I1: Name` heading each. Be exact, because the build and the checks both follow this text.
- **State Machines:** one `### M1: Name` heading each. Every machine needs a build step and an Acceptance Check that cover it. Check one allowed change and one that must be refused.
- **Change Boundary:** the smallest set of paths that covers the work, including tests and lock files. One path per row, from the repository root.
- **Build Order:** each step leaves the repository working and can be reviewed alone. A committed step becomes pending again when you change the step, an interface or state machine it covers, a sequence diagram that shows that interface, or the data model.
- **Acceptance Checks:** each command must fail before the work is done and pass afterwards. Use `all` for regression suites that must pass after every step. Write each as one code span. Commands run from the repository root in a plain shell with no input. Files they generate must be ignored by git.

Derive the checks from the interfaces and state machines. A check derived from existing code only confirms what the code already does.

## Scope

Split on size alone. If one component's design cannot be settled until another is built, that is an open question, and it blocks review. See [decomposition.md](decomposition.md).

## Before review

Compare each diagram with the text and with the other diagrams: names, fields, order, and errors must match. Then render the diagrams as described in [diagrams.md](diagrams.md).

Answer every open question with the engineer. If one cannot be answered, the design is not ready for review.

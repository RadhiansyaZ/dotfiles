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
4. How does data move through it?
5. What did you consider and reject, and why?
6. What breaks in deployment? Migrations, rollback, config, feature flags.
7. What is still unresolved?

Question 5 is required. State which RFC constraint each decision serves. If it serves none, tell the engineer: either the RFC has a gap or the design has an extra part.

## Sections that the tool reads

- **Interfaces:** one `### I1: Name` heading each. Be exact, because the build and the checks both follow this text.
- **Change Boundary:** the smallest set of paths that covers the work, including tests and lock files. One path per row, from the repository root.
- **Build Order:** each step leaves the repository working and can be reviewed alone. Changing a step, or an interface it covers, makes a committed step pending again.
- **Acceptance Checks:** each command must fail before the work is done and pass afterwards. Use `all` for regression suites that must pass after every step. Write each as one code span. Commands run from the repository root in a plain shell with no input. Files they generate must be ignored by git.

Derive the checks from the interfaces. A check derived from existing code only confirms what the code already does.

## Scope

Split on size alone. If one component's design cannot be settled until another is built, that is an open question, and it blocks review. See [decomposition.md](decomposition.md).

## Before review

Answer every open question with the engineer. If one cannot be answered, the design is not ready for review.

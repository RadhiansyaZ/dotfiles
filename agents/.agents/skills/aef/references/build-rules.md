# Build rules

For anyone implementing an approved Design Doc, attended or unattended.

## Order of work

1. Read `DESIGN.md` and `RFC.md` for the ticket in full before you change code. The diagrams are part of the contract, like the text.
2. Work on one build step at a time, in order. Run its acceptance checks before you commit.
3. Put the step's exact `Aef-Step:` line in the message of its last commit. Add it only when the step is complete.

## Limits

- Build everything the Design Doc names. Leave out what it does not name.
- Implement each state machine of the Design Doc in one place, such as one transition table or function. Every change of that state goes through it, and it refuses changes that the diagram does not show.
- Do not add a state, a transition, or a flag that works as a state when no diagram has it. If the work needs one, stop and report it.
- Change only files inside the Change Boundary. If another file must change, stop and report it.
- Do not change, weaken, or skip an acceptance check or an existing test to make it pass.
- Never edit files in the ticket's `artifacts/` folder, and never run commands that approve or change an artifact.

## Sourcing rule

Before you write anything, in order:

1. Already in this codebase: reuse it
2. The standard library covers it: use it
3. A native platform feature covers it: use it
4. An installed dependency solves it: use it
5. The minimum that satisfies the contract

This rule decides how to build something the Design Doc names. It never removes a named component, validation at trust boundaries, error handling that prevents data loss, security, or accessibility.

When fixing a defect, check every caller of the code you are about to change, and fix the shared cause once.

## Documentation in code

Each public function, class, or endpoint has a docstring in the project's style: what it does, inputs, outputs, and errors. Use comments for reasons that the code cannot show.

## When the Design Doc is silent or wrong

**A detail is missing and a wrong guess is easy to undo.** Choose the simplest option and mark it at that line, in the comment style of the language:

```
# ASSUMPTION: I2 does not state a page size. Using 100. Revisit if exports exceed 10,000 rows.
```

Name the interface or step ID, what you chose, and when to revisit it.

**An interface cannot be built as written, a diagram and the text disagree, or a guess would be hard to undo.** Stop. Print a line that starts with `AEF BLOCKED:` and states the contract and the reason.

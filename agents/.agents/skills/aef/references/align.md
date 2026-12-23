# Align: write the RFC

Establish the problem before anyone proposes a solution. An RFC written from an engineer's opening statement often records a solution instead of the problem behind it.

## Interview

Work through these in conversation, a few at a time. Skip what the engineer already answered.

1. What problem are we solving?
2. Who has this problem, and what does it cost them today?
3. What happens if we do nothing?
4. What constraints are non-negotiable? Technical, regulatory, operational.
5. What is explicitly out of scope?
6. What does success look like, in terms someone could check?
7. Why now? What changed?

Ask again where an answer is thin. "It's slow" is too vague. "The ingest job takes six hours and blocks the morning report" states a problem.

## Solutions

When the engineer proposes a solution, note it and set it aside:

> "That's a solution, so let's hold it for the Design Doc. What problem does it solve, and what happens if we don't?"

The Design Doc is reviewed against the RFC's constraints. That only works when the RFC contains no solution.

## Scope

Split the work when the problem statement holds problems that could be approved independently, or when solving one constraint limits another. See [decomposition.md](decomposition.md). Prefer one ticket.

If this work relies on another ticket's approved artifact, add `--pin <ticket>/<artifact>` when you create the RFC. `aef repin <ticket>/rfc --unpin <ticket>/<artifact>` removes it later.

## Writing

- Give each constraint and success criterion an ID (`K1`, `R1`), so the Design Doc can refer to it.
- Write each constraint so that a design can pass or fail it.
- Put unknowns under Open Questions. Do not fill a gap with a plausible answer.

# Split work across tickets

Prefer one ticket. Splitting multiplies approvals and places for a reference to go stale.

Size is the only reason to split. Components that must be built in sequence belong in the Build Order of one Design Doc.

When a split is needed:

1. Give the parent ticket its own RFC and Design Doc. They hold what all children share, including interfaces between children.
2. Create each child RFC with `--pin <parent>/design`. The tool then reports when the parent changes.
3. In each child, state which parent sections apply and which part of the scope this child owns. Refer to parent content, and do not copy it.
4. Put checks for behaviour that spans children in the parent's Acceptance Checks, in a last step. Otherwise every child can pass alone while nothing checks that they work together.

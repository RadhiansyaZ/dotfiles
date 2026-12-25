# Sanity check

A fresh reader shows where an artifact is thinner than it looks. The session that wrote it cannot do this, because it fills gaps from memory.

1. Start a fresh subagent or session with no context from the writing.
2. Give it only the artifact and the artifacts it pins.
3. Ask it to retell in its own words what the artifact says, then ask the questions below. Do not hint at the answers.
4. Look for what it skips, guesses, or gets wrong. Fix the text there, and repeat for the parts you changed.

| Artifact | Ask | The check fails if |
|---|---|---|
| RFC | What problem is being solved? What must any solution satisfy? | It restates a solution as the problem, or cannot list the constraints |
| Design Doc | How does each interface behave, including on failure? Which RFC constraint does each decision serve? What changes state, and is any of it missing from State Machines? What happens on an event that is not allowed? Where do the diagrams disagree with the text or with each other? What would you have to guess to build step S1? | It cannot trace decisions to constraints, or invents behaviour the text left vague |

Record `--sanity passed` only when this was done and the problems were fixed. The engineer can choose to skip it. Then record `--sanity skipped`.

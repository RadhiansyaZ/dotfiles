# Review a build against its Design Doc

This review asks one question: does the implementation match what the Design Doc specifies? Correctness, security, and performance belong to a normal code review.

Use a fresh subagent or session that did not write the code. Give it `DESIGN.md` and the diff. Check both directions: code that no section names, and sections with no matching code.

| Tag | Finding |
|---|---|
| `undesigned:` | In the diff, named nowhere in the Design Doc |
| `drift:` | Implements a named interface, but the signature, guarantee, or error behaviour differs |
| `uncovered:` | A named interface, behaviour, field, or diagram branch with no matching code |
| `implicit-state:` | State that no diagram shows, such as a combination of flags, or a state change that does not go through the one place for it |
| `undoc:` | Public surface with no docstring |
| `weak-check:` | An acceptance check that would still pass if the interface were broken |

One line per finding, location first:

```
ingest/client.py:88: drift: retries 5 times. I2 specifies 3, and callers rely on bounded latency.
```

List the findings and let the engineer decide. Do not fix them during the review.

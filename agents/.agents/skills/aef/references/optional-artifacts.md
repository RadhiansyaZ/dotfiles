# Optional artifacts

Create one only when the engineer asks. Neither affects the ticket's stage.

- **`IMPL.md`:** what was built and where it differs from the Design Doc. Every difference needs an addendum to the Design Doc first.
- **`VERIFY.md`:** a written record of verification. Copy the output of `aef verify` and the commit it ran on. Add findings from the [design review](review.md) if one was done.

They use the same commands as the other artifacts, for example `aef new <ticket>/verify --title "..."`.

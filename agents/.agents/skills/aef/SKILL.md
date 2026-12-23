---
name: aef
description: Local trial of Aetosky's engineering framework with deterministic tooling. Guides engineering work from a problem statement (RFC) to an approved Design Doc, then hands it to /goal or bmad-build-auto. A command-line tool owns all versions, approvals, and gates. Use when the user invokes /aef or asks for aef by name.
disable-model-invocation: true
---

# aef

Align (RFC) → Plan (Design Doc) → implementation. Each ticket has one `RFC.md` and one `DESIGN.md` in `artifacts/<ticket>/`. The framework's work ends with an approved Design Doc. `IMPL.md` and `VERIFY.md` are optional.

The tool decides what is allowed. Your part is the interview, the writing, and the review of content.

## Run the tool

```sh
python3 <this skill's folder>/scripts/aef.py <command>
```

It is written as `aef` below. It needs Python 3.10 or later and must run inside the project's git repository. If it cannot run, stop and tell the engineer. Never edit frontmatter or `ARTIFACTS.md` by hand as a substitute.

## Every session

1. Ask for the ticket ID if the engineer did not give one.
2. Run `aef status <ticket> --json`. Do this again after every command that changes an artifact.
3. Act on `stage`:

| `stage` | What to do |
|---|---|
| `invalid` | Show `errors` and stop. The engineer chooses the fix. |
| `align` | Read [references/align.md](references/align.md) and work on `RFC.md` |
| `plan` | Read [references/plan.md](references/plan.md) and work on `DESIGN.md` |
| `ready` | Offer the handoff described below |

4. Run only commands listed under `allowed`. One exception: `repin` with `--pin` or `--unpin` can work while plain `repin` is blocked. If the engineer asks for something else, give the reason shown in `reason` or `blocked`, and the next allowed command. Do not judge for yourself whether a gate is open.

## Write and review

1. `aef new <ticket>/<artifact> --title "..."` creates the file from its template.
2. Write below the frontmatter. Keep the section names and order. Replace each hint comment with content.
3. `aef lint <ticket>/<artifact>` lists what is missing. Fix the content. Never add filler to satisfy it.
4. Offer the [sanity check](references/sanity-check.md), then run `aef submit <ticket>/<artifact> --sanity passed` or `--sanity skipped`.
5. Give the engineer the file path and a short summary. Name every section you filled from inference, because it reads the same as one they gave you.
6. If they have comments, run `aef request-changes` with one `--comment` per comment, in their exact words. Fill in the Resolution column for each one. "Not changed because X" is a valid resolution.

## Decisions belong to a person

`approve`, `addend`, `request-changes`, and `repin` on an approved artifact record a person's decision. Run one only when the engineer has clearly asked for it in this conversation, and put their name in `--by`. "Looks good" about one section does not approve the document. Never approve a draft on your own initiative.

An approved version must be committed to git before it can change. Ask before you commit.

## Change an approved artifact

- **Small addition or clarification:** `aef addend <ticket>/<artifact> --by NAME --note "..."`
- **Changed content:** `aef revise <ticket>/<artifact> --note "reason"`, then edit and submit again
- **A parent changed:** compare the two documents. If the approved text still holds, tell the engineer why and let them decide on `aef repin <ticket>/<artifact> --by NAME`. Otherwise revise. `repin` updates every outdated pin, also when you only add or remove one, so check each pin line in its output with the engineer.

## Hand off to implementation

Ask which one to use, then show the output of the command. The engineer runs it.

- `aef handoff <ticket> --to goal`: all pending steps in one session. Suits small work.
- `aef handoff <ticket> --to bmad`: the next pending step only. Suits larger work, with a fresh session and a review per step.

For manual work, follow [references/build-rules.md](references/build-rules.md).

After the build, run `aef verify <ticket>`. It runs every acceptance check, compares changed files with the Change Boundary, and lists assumption flags. Go through each flag with the engineer: record it with `aef addend` and delete the flag, or fix the code. Commit the result and verify again. Offer the [design review](references/review.md) for risky changes.

## Read when needed

- [references/decomposition.md](references/decomposition.md): the work looks too large for one ticket
- [references/optional-artifacts.md](references/optional-artifacts.md): the engineer asks for `IMPL.md` or `VERIFY.md`

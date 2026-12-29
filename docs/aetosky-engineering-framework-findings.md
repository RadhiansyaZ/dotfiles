# Aetosky Engineering Framework – Skill Findings

Review of the `aetosky-engineering-framework` skill for its gating flow, its implicit state machines, and which steps can move from model judgement to deterministic scripts.

## Scope

- Source reviewed: the skill's `SKILL.md` and all 18 files under `references/` (about 1,350 lines). The skill has no `scripts/` directory.
- The skill is distributed as an organisation skill (`anthropic-skills:aetosky-engineering-framework`) and synced locally. Local edits can be overwritten by the next sync, so changes should go to the upstream owner.
- Project-level copies of the skill can be older versions. One copy seen during review lacked `revision-handling.md`, `halt.md`, `decomposition.md`, `sanity-check.md`, `verify/review.md`, and `filing/`.

## 1. Gating flow

A gate is closed when the artifact header holds a version, a named human approver, and `Status: Approved`. The model checks all three by reading text, and nothing enforces them.

```mermaid
flowchart TD
    S[Session start] --> F[filing.md integrity check]
    F --> B{artifacts/ exists?}
    B -- no --> BS[filing/bootstrap.md]
    B -- yes --> A{Approved VERIFY not archived?}
    A -- yes --> AR[filing/archive-protocol.md]
    A -- no --> P{Pre-v2 names or headers?}
    P -- yes --> PV[filing/pre-v2-convention.md]
    P -- no --> C[Select active chain]
    PV --> C
    C --> R[Read ticket folder: gate state]
    R --> FL[Sweep ASSUMPTION flags]
    FL --> D[Detect phase from engineer wording]
    D --> G{Prior gate closed?}
    G -- no --> X[Ask for approved prior artifact or offer to draft it]
    G -- yes --> I[Interrogation]
    I --> T{Engineer confirms draft?}
    T -- yes --> TM[Load template, draft, receipt]
    TM --> SC[Sanity check in fresh session, skippable]
    SC --> AP[Human approval closes gate]
```

### Gaps

| ID | Issue | Location |
|---|---|---|
| G1 | Status is stored in three places: filename suffix (`.approved.md`), header (`Status: Approved`), and the `ARTIFACTS.md` row. No rule says which one wins when they disagree. | `references/filing.md`, `references/gate-and-accountability.md` |
| G2 | The phase is detected from the engineer's wording. "Review" or "done" routes to Verify even when the RFC is still Draft. Step 5 of the integrity check already derives the gate state, so the phase could be derived from it. | `SKILL.md` Tier 2 table |
| G3 | The Verify gate requires "an implementation", which is never defined. The `IMPL-*` file type exists in the naming convention, but no IMPL artifact template or lifecycle exists. `implement/template.md` holds code documentation standards only. The Verify gate does not require an approved IMPL. | `SKILL.md`, `references/filing.md` |
| G4 | Approved parents can go stale. A Design Doc records `Parent artifact: RFC v1.0`. If the RFC is revised to v1.1, the Design Doc gate still reads as closed. Re-gating is described only for decomposed cycles. | `references/revision-handling.md` |
| G5 | Author and approver can be the same person. The author field is `AI-drafted, [engineer]`, and nothing stops that engineer from being the approver, which removes independent review. | `references/gate-and-accountability.md` |
| G6 | Version rules are unclear. Templates start at v0.1, revision bumps the minor version, and the index example shows `v1.0 Approved`. No rule says when the major version changes. | templates, `references/revision-handling.md` |
| G7 | "Record that the sanity check was skipped knowingly" has no defined place. No header field or template section exists for it. | `references/sanity-check.md` |
| G8 | The archive trigger "VERIFY `Approved` with no later Draft" does not say a later Draft of which artifact. | `references/filing.md` step 2 |
| G9 | A halt document is deleted "when the artifact it fed reaches Draft", but a halt document has no link to a specific artifact. | `references/halt.md` |

## 2. Implicit state machines

The skill holds five state machines spread across fragments. None is declared in one place.

### A. Artifact status (per file)

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> InReview
    InReview --> Approved: named approver
    InReview --> RevisionRequested
    RevisionRequested --> Draft: minor version +1, approver cleared
    Approved --> Draft: revision of approved parent (decomposition only)
```

Undefined transitions: whether Draft can move directly to Approved, who sets In Review, and whether an Approved artifact in a linear chain can be revised.

### B. Cycle (per ticket, derived from A)

```mermaid
stateDiagram-v2
    [*] --> None
    None --> Align: RFC started
    Align --> Plan: RFC Approved
    Plan --> Implement: Design Doc Approved
    Implement --> Verify: implementation exists (undefined, see G3)
    Verify --> Complete: Verification Record Approved
    Complete --> Archived: engineer confirms
```

With decomposition, a parent cycle waits on every child. The parent Verification Record covers contracts that span children, and the tree archives as a unit.

### C. Session

```mermaid
stateDiagram-v2
    [*] --> Integrity
    Integrity --> ChainSelected
    ChainSelected --> PhaseConfirmed
    PhaseConfirmed --> Blocked: prior gate open
    PhaseConfirmed --> Interrogating
    Interrogating --> Drafting: engineer confirms
    Drafting --> SanityCheck
    SanityCheck --> AwaitingApproval
    Interrogating --> Halted
    Drafting --> Halted
    Halted --> Integrity: resume
```

### D. Assumption flag

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> Resolved: becomes a test case
    Open --> AcceptedGap: approver named
```

Lint states `no-section` and `no-trigger` apply while a flag is Open. Any Open flag blocks Verification Record approval.

### E. Coverage row

Each row is either `✓` with a named test whose `Derived from` cites a Design Doc section, or `✗` with a matching row in the Gaps table.

## 3. Deterministic script candidates

Anything that reads or writes headers, filenames, the index, or grep output can be a script. The model keeps the judgement work: interrogation, solution-creep detection, the sanity-check retelling, conformance review, and mapping coverage meaning.

| Script | Replaces | Gaps addressed |
|---|---|---|
| `aef state [ticket] --json` | Integrity steps 1–5, gate check, and phase detection. Reads folder, headers, and index. Returns artifacts, statuses, approvers, derived phase, gate state, next allowed action, and errors where status sources disagree. Compares each `Parent artifact` version with the parent's latest Approved version. | G1, G2, G4, G8 |
| `aef transition <file> <status> [--approver NAME]` | Manual status edits. Enforces machine A, rejects Approved without an approver or with approver equal to author, bumps the version on revision, clears the approver, renames the file, and updates the index row. | G1, G5, G6 |
| `aef new <RFC\|DESIGN\|VERIFY> <ticket> <slug>` | Manual header filling. Creates the file from the template with the correct name and fills `Parent artifact` from the latest Approved parent. | G3 (once IMPL is defined), G4 |
| `aef lint <file>` | Rules spread through prose: header fields present, sections in template order, every `✗` coverage row has a Gaps row, every test case has `Derived from`, review tags come from the known set, Revision Notes exist after a revision request, sanity-check field present. | G7 |
| `aef flags <src>` | The grep in filing step 6. Returns a structured table and classifies `no-section` and `no-trigger` (a `Ceiling:` line with no revisit trigger). | Machine D |
| `aef verify-ready <ticket>` | Verification Record approval preconditions: zero Open flags or accepted gaps with approver, no `✗` without a Gaps row, lint passes. | Machines D and E |
| `aef archive <ticket>`, `aef bootstrap` | Archive and bootstrap protocols. Archive refuses while a parent or sibling is open. Both keep the confirmation prompt. | Decomposition rule |
| `aef index --rebuild \| --check` | Hand-maintained `ARTIFACTS.md`. The index is generated from headers, and only `Description` stays hand-written. | G1 |
| `aef halt write \| read \| clear` | Halt document handling: overwrite only, never indexed, linked to one artifact path. | G9 |

### Proposed session order

```mermaid
flowchart TD
    A[Run aef state --json] --> B{Errors?}
    B -- yes --> C[Show errors and stop]
    B -- no --> D[Phase = state.next_phase; confirm only if engineer intent conflicts]
    D --> E{Gate open?}
    E -- yes --> F[Report state.blocking_artifact]
    E -- no --> G[Load phase fragment; model runs interrogation and drafting]
    G --> H[Before approval: aef lint, aef verify-ready for VERIFY, then sanity check]
    H --> I[Status changes only through aef transition]
```

### Priority

`aef state` and `aef transition` deliver most of the value. Together they replace most of `filing.md` and `gate-and-accountability.md` and close G1, G2, G4, G5, and G6. The other scripts can follow.

## 4. Decisions needed before implementation

| Decision | Options | Recommendation |
|---|---|---|
| Status source of truth (G1) | Header, filename, or index | Header; generate filename suffix and index from it |
| Definition of "implementation" (G3) | Add a real IMPL artifact and lifecycle, or drop `IMPL` from naming and have the Verify gate check a diff against a base ref | Open; affects `aef new` and `aef state` |
| Approver must differ from author (G5) | Enforce in `aef transition`, or leave as guidance | Organisation policy decision, not a script choice |
| Where scripts live | Upstream organisation skill, or a local fork for trial | Open; local edits to the synced skill can be overwritten |

<!-- Disposable delivery pilot probe. -->

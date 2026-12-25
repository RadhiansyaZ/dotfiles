# Diagrams in a Design Doc

Write diagrams as Mermaid in a fenced block marked `mermaid`, inside the section they belong to. Do not link to image files, because nobody can review a change to them in a diff.

## Choose by the question

| Question | Diagram |
|---|---|
| What are the parts, and what connects them? | `flowchart` |
| What data exists, and how is it related? | `erDiagram` for stored data, `classDiagram` for objects and messages |
| Who calls whom, in what order, and what happens on failure? | `sequenceDiagram` |
| What states can a thing be in, and what moves it between them? | `stateDiagram-v2` |
| How does a rule with several branches decide? | `flowchart` with decision nodes |

One diagram answers one question. Split a diagram that has more than about 12 nodes or messages. Use the same name for the same thing in every diagram, in the interfaces, and in the code.

## Examples

**System Architecture.** Label each arrow with what it carries. Mark parts that already exist.

```mermaid
flowchart LR
    client[Client] -->|I1 request, I2 status| api[Export API]
    api -->|job status| db
    api -->|job ID| queue[(Job queue, existing)]
    queue -->|job ID| worker[Export worker]
    worker -->|job status| db[(Exports database)]
    worker -->|CSV file| store[(File storage, existing)]
```

**Data Model.** Give each field a type, and mark keys. Put limits and allowed values in the comment string.

```mermaid
erDiagram
    CUSTOMER ||--o{ EXPORT_JOB : requests
    EXPORT_JOB ||--o| EXPORT_FILE : produces
    CUSTOMER {
        uuid id PK "existing table"
    }
    EXPORT_JOB {
        uuid id PK
        uuid customer_id FK
        string status "queued, running, done, failed"
        int attempts "0 to 3"
    }
    EXPORT_FILE {
        uuid job_id PK, FK
        string path UK
        int size_bytes
    }
```

**Data Flow.** Start a label with the interface ID. Show every failure that the interface names.

```mermaid
sequenceDiagram
    actor Client
    participant API as Export API
    participant Queue as Job queue
    participant Worker as Export worker
    participant Store as File storage
    Client->>API: I1 POST /exports
    alt request is invalid
        API-->>Client: 400 with the invalid field
    else request is valid
        API->>Queue: job ID
        API-->>Client: 202 with the job ID
    end
    Queue->>Worker: job ID
    loop up to 3 attempts
        Worker->>Store: write the CSV file
    end
    Client->>API: I2 GET /exports/ID
    API-->>Client: 200 with the status
```

**State Machines.** Put this under a heading such as `### M1: EXPORT_JOB.status`. Use the values of the field as state names. Name the event on each arrow, and add the condition when one event can lead to two states. A state with no way out must be final.

```mermaid
stateDiagram-v2
    [*] --> queued: I1 accepted
    queued --> running: worker takes the job
    running --> done: file written
    running --> queued: attempt 1 or 2 failed
    running --> failed: attempt 3 failed
    done --> [*]
    failed --> [*]
```

Below the diagram, state the rest of the rule: "Stored in `EXPORT_JOB.status`. An event with no arrow raises `InvalidTransition` and changes nothing."

## Check that each diagram renders

`aef lint` checks the type of a diagram and the interface IDs in it. In a state diagram it also checks that there is a start, that every arrow names an event, that every state can be reached and left, and that no event leads to two states. It does not check the Mermaid syntax. Render the file with a tool that the machine already has, such as `glowm --pdf DESIGN.md > /tmp/design.pdf`, `mmdc`, or an editor preview, and look at the result. If there is none, tell the engineer that the diagrams were not rendered.

Common causes of a broken diagram:

- `;` in a sequence message ends the message. Use a comma.
- `end` in lowercase as a flowchart node ID. Use another ID.
- Brackets or quotes in a flowchart label. Put the whole label in double quotes: `api["Export API (v2)"]`.
- A space or `?` in the name of an ER field. Put the detail in the comment string.

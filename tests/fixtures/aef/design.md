# Title

## System Architecture

Two scripts.

```mermaid
flowchart LR
    user[User] -->|I1 NAME| greet[src/greet.sh]
    user -->|I2 NAME| bye[src/bye.sh]
```

## Components and Responsibilities

| Component | Owns | Does not own |
|---|---|---|
| `src/greet.sh` | The greeting | The farewell |
| `src/bye.sh` | The farewell | The greeting |

## Data Model

None: the scripts pass one string.

## State Machines

None: the scripts keep no state.

## Interfaces

### I1: Greeting

`sh src/greet.sh NAME` prints `Hello, NAME`.

### I2: Farewell

`sh src/bye.sh NAME` prints `Bye, NAME`.

## Dependencies

None

## Discovery Record

| Need | Existing thing to build on |
|---|---|
| Print text | `printf` in the shell |

## Data Flow

```mermaid
sequenceDiagram
    actor User
    User->>greet.sh: I1 NAME
    greet.sh-->>User: Hello, NAME
```

```mermaid
sequenceDiagram
    actor User
    User->>bye.sh: I2 NAME
    bye.sh-->>User: Bye, NAME
```

## Tradeoffs Considered and Rejected

| Option | Rejected because |
|---|---|
| Python script | A shell script is enough |

## Deployment Considerations

None

## Change Boundary

| Path | Reason |
|---|---|
| `src/**` | Scripts |

## Build Order

| Step | Work | Covers | Depends on |
|---|---|---|---|
| S1 | Add the greeting script | I1 | - |
| S2 | Add the farewell script | I2 | S1 |

## Acceptance Checks

| Check | Step | Covers | Command |
|---|---|---|---|
| C1 | S1 | I1 | `test "$(sh src/greet.sh Ann)" = "Hello, Ann"` |
| C2 | S2 | I2 | `sh src/bye.sh Ann \| grep -qx "Bye, Ann"` |
| C3 | all | - | `test -d src` |

## Open Questions

None

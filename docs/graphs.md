
# Graphs


## Auth


| Column | What it describes | Examples |
|---|---|---|
| `auth_type` | Authentication protocol or package used | `Kerberos`, `NTLM`, `Negotiate` |
| `logon_type` | Kind of logon session | `Network`, `Service`, `Batch`, `RemoteInteractive` |
| `auth_orientation` | Authentication action or event kind | `LogOn`, `LogOff`, `TGT`, `TGS` |
| `success` | Whether authentication succeeded | `Success`, `Fail` |

## Category tokens




The source and destination **computers** are used separately: they identify the host relationship in the graph. In the category-building code, the comparison is between the two user fields.

| ID | auth_type| logon_type | auth_orientation | success | same_user|
|---:|---|---|---|---|---:|
| 0 | <PAD> |  |  |  |  |
| 1 | <UNK> |  |  |  |  |
| 2 | NTLM | Network | LogOn | Success | 0 |
| 3 | Kerberos | Network | LogOn | Success | 0 |
| 4 | MICROSOFT_AUTHENTICATION_PACKAGE_V1_0 | Network | LogOn | Success | 1 |
| 5 | NTLM | Network | LogOn | Fail | 0 |
| 6 | MICROSOFT_AUTHENTICATION_PAC | Network | LogOn | Success | 1 |
| 7 | MICROSOFT_AUTHENTICATION_PACKAGE | Network | LogOn | Success | 1 |
| 8 | MICROSOFT_AUTHENTICATION_PACKAG | Network | LogOn | Success | 1 |
| 9 | Negotiate | Unlock | LogOn | Success | 1 |
| 10 | MICROSOFT_AUTHENTICATION_PACKAGE_V1_0 | Network | LogOn | Fail | 1 |
| 11 | MICROSOFT_AUTHENTICATION_PACKAG | Network | LogOn | Fail | 1 |
| 12 | Negotiate | Interactive | LogOn | Success | 1 |
| 13 | Negotiate | RemoteInteractive | LogOn | Success | 1 |
| 14 | MICROSOFT_AUTHENTICATION_PACKAGE_V1 | Network | LogOn | Success | 1 |
| 15 | MICROSOFT_AUTHENTICATION_PACKAGE_ | Network | LogOn | Success | 1 |
| 16 | Negotiate | Unlock | LogOn | Fail | 1 |
| 17 | Negotiate | Interactive | LogOn | Fail | 1 |
| 18 | MICROSOFT_AUTHENTICATION_PA | Network | LogOn | Success | 1 |
| 19 | MICROSOFT_AUTHENTICATION_PACK | Network | LogOn | Success | 1 |
| 20 | Negotiate | RemoteInteractive | LogOn | Fail | 1 |
| 21 | Negotiate | CachedInteractive | LogOn | Success | 1 |
| 22 | MICROSOFT_AUTHENTICATION_PACKA | Network | LogOn | Success | 1 |
| 23 | Negotiate | NetworkCleartext | LogOn | Success | 1 |
| 24 | Kerberos | Network | LogOn | Fail | 0 |
| 25 | MICROSOFT_AUTHENTICATION_PACKAGE_V1_ | Network | LogOn | Success | 1 |
| 26 | MICROSOFT_AUTHENTICATION_PACKAGE_V | Network | LogOn | Success | 1 |
| 27 | Negotiate | CachedInteractive | LogOn | Fail | 1 |
| 28 | Wave | Unlock | LogOn | Success | 1 |
| 29 | MICROSOFT_AUTHENTICATION_PACKAGE_V1_ | Network | LogOn | Fail | 1 |
| 30 | MICROSOFT_AUTHENTICATION_PACKAGE_V | Network | LogOn | Fail | 1 |
| 31 | Negotiate | NetworkCleartext | LogOn | Fail | 1 |
| 32 | MICROSOFT_AUTHENTICATION_PACKAGE | Network | LogOn | Fail | 1 |
| 33 | MICROSOFT_AUTHENTICATI | Network | LogOn | Success | 1 |
| 34 | MICROSOFT_AUTHENTICATION_PACKAGE_ | Network | LogOn | Fail | 1 |
| 35 | MICROSOFT_AUTHENTICATION_PACKAGE_V1_0 | Interactive | LogOn | Fail | 1 |
| 36 | Wave | Unlock | LogOn | Fail | 1 |
| 37 | Negotiate | Interactive | LogOn | Success | 0 |


Same User  `0` or `1` compares **source user** with **destination user**, not the hosts.

- `0`: `source_user == destination_user`
- `1`: `source_user != destination_user`

## Example 

| Time | Host event | Result | Category token |
|---:|---|---|---:|
| 145435 | C17693 → C1759 | Fail | 5 |
| 146612 | C17693 → C1759 | Fail | 5 |
| 146650 | C17693 → C1759 | Fail | 5 |
| 147076 | C17693 → C926 | Fail | 5 |
| 147141 | C17693 → C1759 | Fail | 5 |
| 147197 | C17693 → C3468 | Fail | 5 |
| 150786 | C17693 → C1759 | Success | 2 |
| 150847 | C17693 → C1759 | Success | 2 |
| 150885 | C17693 → C1003 | Success | 2 |
| 151036 | C17693 → C305 | Success | 2 |

C17693 → C1759 occurred six times—four failures with token 5, then two successes with token 2

That summary combines events across 5,601 seconds. Phase 2 builds a rolling graph from only the previous 300 seconds for each target event, so those ten rows would not all appear in one actual graph snapshot.

| Time | Host event | Result | Category token |
|---:|---|---|---:|
| 145435 | C17693 → C1759 | Fail | 5 |
| 146612 | C17693 → C1759 | Fail | 5 |
| 146650 | C17693 → C1759 | Fail | 5 |
| 147141 | C17693 → C1759 | Fail | 5 |
| 150786 | C17693 → C1759 | Success | 2 |
| 150847 | C17693 → C1759 | Success | 2 |

```mermaid
flowchart LR
    A[C17693] -->|6 events: 4 Fail, 2 Success| B[C1759]
    A -->|1 Fail| C[C926]
    A -->|1 Fail| D[C3468]
    A -->|1 Success| E[C1003]
    A -->|1 Success| F[C305]
```


For example, consider the event at 150885, C17693 → C1003, with token 2. Its prior 300-second window is [150585, 150885). From your table, only the two earlier events at 150786 and 150847 fall inside that window:

```mermaid
flowchart LR
    A[C17693] -->|Prior edge: 2 Success events, token 2| B[C1759]
    A -.->|Target at 150885; predict its category| C[C1003]
```




## Context Sequences: HDFS and LANL

A context sequence is the ordered history used to model one target event. The target event is not part of its own context.

### HDFS example

The HDFS example groups event IDs by machine and uses up to the previous 10 IDs as context.

For the 11th event in the first sequence:

- **Context:** `5, 5, 5, 22, 11, 9, 11, 9, 11, 9`
- **Target to predict:** `26`

These are raw event IDs from the file; the preprocessor remaps them internally.

### LANL thesis example — Phase 1

For a target authentication event at time `151648`:

- **Target event:** `C17693 → C728`
- **Context:** the previous 10 eligible LogOn events from source computer `C17693`
- **Context category tokens:** `[5, 5, 5, 5, 5, 5, 2, 2, 2, 2]`
- **Target category token:** `2`

The context events can have different destination computers. Token `5` represents an NTLM Network LogOn failure; token `2` represents an NTLM Network LogOn success. In this example, both categories indicate that the source and destination users are the same.

Phase 1 uses the previous 10 eligible events from the same source computer, within its one-day time limit. The model learns to predict the target event's category from that context.

### Difference in Phase 2

Phase 2 builds a graph from only the previous 300 seconds. For the target at time `151648`, the latest event in the list above is at `151036`, which is 612 seconds earlier. Therefore, none of those listed events is inside that target's Phase 2 time window.

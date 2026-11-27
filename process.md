

Pipelines:

```text
Authentication logs
        ↓
Build historical graphs
        ↓
GRU encodes each computer’s event history
        ↓
GNN combines information from connected computers
        ↓
Context vector for the target event
        ├── Prediction head → predicts event category during training
        └── Interpreter → novelty score → alert or no alert
```

**1. Graph construction happens first**

The graph generator uses the previous 300 seconds of activity to create connections, histories, and statistics. The GRU/GNN then learns representations **from that graph**.

**2. The context builder contains the encoder and prediction head**

- **GRU:** summarizes each computer’s recent event sequence.
- **GNN:** combines those summaries with information from neighboring computers.
- **Prediction head:** acts as a simple decoder, predicting the target’s event category—for example, “NTLM Network LogOn Success.”

It predicts **event category**, not “attack” or “normal.” Learning this task produces the context vectors used by the interpreter.

**3. The interpreter decides whether the context is unusual**

It compares the target’s context vector with training-reference vectors of the **same event category**.

```text
Close to reference contexts → lower novelty score
Far from reference contexts → higher novelty score

Score > threshold → alert
```

This version uses nearest-neighbor distance. **It does not form DBSCAN clusters or assign attack labels to clusters.**

**4. Red Team labels have two roles**

For the 2,163 development events, we use Red Team matches to:

- Choose the threshold that maximizes F1 while keeping the nonmatch alert rate at or below 5%.
- Compare the resulting alerts against the recorded labels.

That comparison produces your table:

| Recorded label | Alert | No alert |
|---|---:|---:|
| Red Team match | **335** detected attacks | **17** missed attacks |
| No Red Team match | **31** false alerts | **1,780** nonmatches without alerts |

So these are **event-level decisions**, one decision per target graph. Because the same development labels select the threshold and produce this table, it measures **development performance**, not independent test performance.
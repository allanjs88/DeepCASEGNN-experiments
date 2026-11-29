# Frozen-model evaluation on later LANL events

Model: `/home/allanmurillo/Documents/src/deepcase/DeepCASE-GNN/Tests/deepcase-test-exp1/runs/epochs30`. No model fitting, reference fitting, or threshold tuning occurred.

| Metric | Value |
|---|---:|
| Events | 8,539 |
| Known attacks | 350 |
| Nonmatches | 8,189 |
| Precision | 60.20% |
| Recall | 86.86% |
| F1 | 71.11% |
| False-alert rate | 2.45% |
| Frozen threshold | 8.916759491 |

| Actual label | No alert | Alert |
|---|---:|---:|
| Known attack | 46 (FN) | 304 (TP) |
| Nonmatch | 7988 (TN) | 201 (FP) |

All target timestamps are greater than 1072594. Graphs were rebuilt from raw
authentication history, using the preceding 300 seconds and excluding same-timestamp
events. Red Team records were matched to existing raw events, not inserted as features.
Labels were used only to verify labels and calculate evaluation metrics.

The selected later events are the historical Phase 3 evaluation sample. They were
excluded from this model's training and threshold tuning, but belong to the same
previously studied campaign: this is not a new independent campaign. Negatives are
sampled nonmatches, not verified benign activity; precision/F1 depend on this sample.

See [predictions.csv](predictions.csv) for every score, alert, label, and TP/FP/FN/TN
outcome. [metrics.json](metrics.json) records input hashes and scan provenance.

## Example event decisions

First two events per outcome, in source-row order (not representative samples).

| Auth row | Time | Source → destination | Red Team match | Novelty score | Alert | Outcome |
|---|---:|---|---:|---:|---:|---|
| 206208792 | 1072660 | C17693 → C2519 | 1 | 14.2927 | 1 | TP |
| 206223565 | 1072710 | C17693 → C2519 | 1 | 24.0011 | 1 | TP |
| 206209386 | 1072662 | C17693 → C3288 | 1 | 6.8081 | 0 | FN |
| 206844589 | 1074754 | C17693 → C1737 | 1 | 8.7708 | 0 | FN |
| 213750038 | 1098634 | C15196 → C231 | 0 | 9.8024 | 1 | FP |
| 223442549 | 1148010 | C17933 → C754 | 0 | 10.1903 | 1 | FP |
| 206191236 | 1072603 | C14447 → C586 | 0 | 5.8422 | 0 | TN |
| 206426895 | 1073383 | C1726 → C2162 | 0 | 2.5467 | 0 | TN |

Verification: all 8,539 novelty scores match the archived Phase 3 later-event scores within absolute tolerance 1e-4 and relative tolerance 1e-5.

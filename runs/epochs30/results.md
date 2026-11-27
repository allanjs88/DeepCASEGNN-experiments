# Phase 3 experiment: epochs30

Source: [metrics.json](metrics.json). This report reads saved results; it does not retrain the model.

The run completed **13 epochs** and selected **epoch 10**.
Its development F1 was **93.31%**.

![Training loss and development confusion matrix](results.png)

[Vector figure (SVG)](results.svg)

## Attack-alert results

| Metric | Value |
|---|---:|
| Development events | 2,163 |
| Known attack events | 352 |
| Nonmatching events | 1,811 |
| Precision: TP / (TP + FP) | 91.53% |
| Recall: TP / (TP + FN) | 95.17% |
| F1: 2TP / (2TP + FP + FN) | 93.31% |
| False-alert rate: FP / (FP + TN) | 1.71% |
| Novelty threshold (alert when score > threshold) | 8.916759491 |

| Recorded label | No alert | Alert |
|---|---:|---:|
| Nonmatch | 1,780 (TN) | 31 (FP) |
| Known attack | 17 (FN) | 335 (TP) |

Precision describes how many alerts match known attacks; recall describes how many
known attacks were detected. Nonmatches have no matching Red Team label and are
not necessarily verified benign events.

## Understanding the training history

Each epoch is one pass through the 45,000 training graphs. `training_nll` is
the mean event-category prediction loss during training. `validation_nll` is
the loss on the separate 5,000 pre-attack calibration graphs. **Lower is better;
these numbers are not accuracy percentages or attack-detection F1.**

The best calibration loss was **0.302831** at epoch
**10**. The model restores this epoch's weights. With patience 3,
training stops after three consecutive epochs without a new lowest calibration
loss; an epoch limit is a maximum, not a required number of epochs.

| Epoch | Training NLL | Calibration NLL (`validation_nll`) | Selected |
|---|---:|---:|---|
| 1 | 0.422101 | 0.330424 |  |
| 2 | 0.330891 | 0.323189 |  |
| 3 | 0.318716 | 0.314590 |  |
| 4 | 0.310184 | 0.308338 |  |
| 5 | 0.305892 | 0.310462 |  |
| 6 | 0.303330 | 0.307800 |  |
| 7 | 0.300740 | 0.307331 |  |
| 8 | 0.297514 | 0.312760 |  |
| 9 | 0.295243 | 0.313896 |  |
| 10 | 0.292324 | 0.302831 | Yes |
| 11 | 0.290588 | 0.308983 |  |
| 12 | 0.290172 | 0.304178 |  |
| 13 | 0.287983 | 0.304548 |  |

## Interpretation

This experiment uses context 10, a 64-unit GRU, two GraphSAGE layers, Adam at
0.003, and a category-conditioned fifth-neighbor novelty interpreter.
Development labels select the alert threshold under a 5% nonmatch alert-rate
cap. The final alert metrics are measured on those same 2,163 development
events, so they are **threshold-tuning results, not independent test results**.
The 5,000 calibration graphs used for epoch selection are a different set.

For this epochs30 run, epoch 10 was best and epochs 11–13 did not improve
calibration loss. Restoring epoch 10 reproduced the original Phase 3 winner's
development results: 335 detected attacks, 31 false alerts, and 17 missed attacks.
The additional epochs did not improve these results. Later-event evaluation
is not included in this report.

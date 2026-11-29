# Test the saved model on later authentication events

This folder performs inference with `deepcase/runs/epochs30/model.pt` and its matching
`interpreter.npz`. Both are necessary: the model encodes graphs; the interpreter
stores reference vectors, scaling, neighbor count, and the frozen alert threshold.
Nothing is trained or calibrated here.

Run from `Tests/deepcase-test-exp1/deepcase` with the Python environment activated:

```bash
python -m deepcase.test_validation.evaluate
```

The default results directory is `deepcase/test_validation/results`. Existing directories
are never overwritten. For another evaluation:

```bash
python -m deepcase.test_validation.evaluate --output test_validation/results_repeat
```

## Data flow

1. Select the 8,539 historical evaluation events after timestamp 1,072,594 from
   `deepcase/exp1-data/predictions_matched.csv`. This includes 350 Red Team matches and
   8,189 sampled nonmatches. Old prediction scores are ignored.
2. Scan raw `auth.txt` in `DeepCASE/example/data/lanl` using the existing C filter
   (GCC required). Rebuild graph snapshots using all eligible events in each
   target's previous 300 seconds, not only the selected target events.
3. Compare target timestamp, user, computers, and category with the selected
   metadata. Independently verify attack labels against raw `redteam.txt`.
4. Encode graphs with the saved GRU/GNN. Standardize vectors using saved training
   statistics; compute distance to the fifth same-category reference neighbor.
5. Apply the saved threshold with `score > threshold`. Red Team labels are not
   passed into the encoder, distance scorer, or alert decision.
6. Compare alerts with labels and write classification results.

We use existing attack events from the raw log; we do not insert Red Team rows
into authentication history. The fixed threshold makes this an evaluation of the
saved model rather than another threshold-tuning experiment.

## Outputs

- `results.md`: readable metrics and confusion matrix.
- `metrics.json`: metrics, frozen threshold, input/source hashes, and scan counts.
- `predictions.csv`: one row per event with raw row ID, timestamp, computers,
  category, Red Team label, novelty score, alert, and TP/FP/FN/TN outcome.
- `graphs.pt`: rebuilt later-event graph snapshots (evaluation-specific schema).
- `ranges.txt` and `filter`: extraction time ranges and compiled helper.

Overrides: `--model-dir`, `--auth`, `--redteam`, `--events`, and `--output`.
Use the model and interpreter from the same run. Raw files and saved models
remain read-only. A full raw-log scan is substantial; no training is started.

## How to interpret results

These targets occur after the development period and are excluded from this
model's fitting, epoch selection, and threshold tuning. However, they are the
previously studied Phase 3 later-event sample from the same campaign, not an
untouched external dataset. Negatives are sampled nonmatches; they are not
confirmed harmless events. Precision and F1 describe this selected population.

Compare with the archived later-event metrics for `hidden64_knn`, not the 93.31%
development F1. The archived later-event F1 is 71.11%. Reproducing it checks the
saved-model inference pipeline; it does not establish performance on a new campaign.

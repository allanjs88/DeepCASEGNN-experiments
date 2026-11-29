> Commands run from the model directory (`deepcase-test-exp1/deepcase`). See [README.md](README.md) for the current layout and commands. Paths describing data below are relative to this `deepcase/` folder.

# Simple DeepCASE GRU + GNN

Start with `main.py`. This is a readable copy of Phase 3's selected
`hidden64_knn` pipeline, with one model and training/validation only.

- `main.py`: load, train, interpret, validate, save.
- `model.py`: training loop and best-validation-epoch selection.
- `context_builder.py`: event embedding, GRU host histories, two GraphSAGE
  layers, and event-category prediction head.
- `interpreter.py`: category-conditioned fifth-neighbor distance and threshold.
- `data.py`: load the existing Phase 3 graph cache and keep ten history tokens.

## Code organization

The existing DeepCASE training code stays at the top level. All code for
creating graph inputs lives separately in `graph_generation/`:

```text
deepcase-test-exp1/
├── main.py                 # Run training and validation
├── model.py             # Training loop
├── context_builder.py      # GRU + GraphSAGE model
├── interpreter.py          # Context novelty scoring
├── data.py                 # Read prepared graphs
├── graph_generation/
│   ├── __init__.py
│   ├── generate_graphs.py  # Raw logs -> graphs.pt
│   ├── graph_builder.py    # Causal graph snapshots
│   ├── phase3_filter.c     # Fast raw-log filtering
│   └── test_generate_graphs.py
├── pyproject.toml          # Shared dependencies
├── exp1-data/              # Local experiment inputs and graph caches
│   ├── predictions_matched.csv
│   ├── vocabulary.json
│   ├── phase3_cache/       # Original audit.json only (old graphs.pt removed)
│   └── graph_cache/        # Generated graphs.pt used by default
└── runs/                   # Model outputs
```

From this folder, the two independent commands are:

```bash
# Prepare inputs (only when a new cache is needed):
python -m deepcase.graph_generation.generate_graphs

# Train using those inputs:
python -m deepcase.main --cache exp1-data/graph_cache/graphs.pt
```

`python -m deepcase.main` uses the generated cache at `exp1-data/graph_cache/graphs.pt` by default.
Training does not import or execute the graph generator. Existing outputs and
the active training process are unaffected by this organization.

The generator's small synthetic test can be run separately:

```bash
python -m unittest deepcase.graph_generation.test_generate_graphs -v
```

Run from the repository root using the existing Phase 3 environment:

```bash
.venv/bin/python -m deepcase.main
```

Quick smoke run (does not reproduce the full result):

```bash
.venv/bin/python -m deepcase.main \
  --epochs 1 --limit 128 --output /tmp/deepcase-simple-smoke
```

To install in a new environment, use Python 3.12 (the tested version).
From this example's directory:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e .
python -m deepcase.main
```

```bash
python -m deepcase.main --epochs 50 --output runs/epochs50
```


`pyproject.toml` lists the five direct runtime dependencies, pinned to the
working Phase 3 versions. The first install command selects the CPU PyTorch
build used by that experiment.

The default cache is `exp1-data/graph_cache/graphs.pt`. Training
uses the existing causal graphs, so no raw-data scan is needed. It does not
import the old experiment runners. Dependencies are the existing Phase 3
Python 3.12 environment; its exact versions are recorded in
`../../deepcase-test/requirements-phase3-lock.txt`.

Experiment inputs were copied with SHA-256 verification; the originals remain
available for existing experiments and running processes. The old copied `phase3_cache/graphs.pt` has been removed; its audit remains
for provenance. Training now uses the newly generated `  /graphs.pt`. Raw
LANL files remain at `DeepCASE/example/data/lanl`; only derived inputs live in
`exp1-data`. Existing model outputs remain in `runs/simple`.

## What is preserved

Context 10, embedding 32, hidden size 64, two mean-aggregation GraphSAGE
layers, dropout 0.1, Adam at 0.003, batch size 128, seed 7, gradient clipping
5, up to 10 epochs, patience 3, and restoration of the lowest validation NLL.
The interpreter standardizes up to 20,000 training references and measures
distance to the fifth same-category neighbor. Missing categories score 1e6.
The development threshold maximizes F1 under a 5% nonmatch alert-rate cap;
alerts use strict `score > threshold`.

The cache supplies 45,000 training graphs and 5,000 pre-attack calibration
graphs. Calibration selects the epoch. The 2,163 development graphs (352
matches, 1,811 nonmatches, timestamp <= 1,072,594) tune the interpreter and
produce validation metrics. Later evaluation graphs are not scored or used.
The serialized cache contains them, but `load_data` excludes them.
Validation metrics are measured on the threshold-tuning data, not an
independent test. Attack labels do not enter neural training.

Phase 3 selected this candidate by development F1 (0.9331), not by later
results. Its archived later F1 was 0.7111. Those historical values come from
`../../deepcase-test/runs/phase3_optimization/metrics.md`; a smoke run is not a
reproduction. The original attention/DBSCAN Interpreter is not part of this
winning pipeline, so it has not been substituted for the novelty scorer.

Outputs go to `runs/simple`: model weights and vocabulary (`model.pt`),
interpreter references/scaling/threshold (`interpreter.npz`), validation
scores/labels/decisions (`validation.npz`), and training/validation metrics
(`metrics.json`). Use a separate `--output` directory to keep another run.

## What is `graphs.pt`?

`graphs.pt` is a PyTorch file containing **prepared input data**, not trained
weights. It saves the costly conversion from raw authentication logs to small
host graphs, so each training run can reuse the same inputs. `model.pt` is the
separate file containing trained weights.

The default `--cache` in `main.py` points to the generated cache at
`exp1-data/graph_cache/graphs.pt`. You can generate a new cache separately
and pass its path explicitly on your next training run.

### Generate a local cache

Run these commands from `Tests/deepcase-test-exp1/deepcase`, using its activated Python
environment. Run the generator after the current training finishes: it scans
the full raw authentication file and can take substantial time and disk I/O.

```bash
python -m deepcase.graph_generation.generate_graphs
python -m deepcase.main --cache exp1-data/graph_cache/graphs.pt
```

The generator writes `exp1-data/graph_cache/graphs.pt` and `audit.json`, plus the
filter executable and its time-range file. It refuses an existing output
directory, so it cannot replace the cache used by a running process. Choose
another directory with `--output exp1-data/graph_cache_new` for another build.
It does not train a model or change the default cache path in `main.py`.

Inputs (all read-only):

- Raw LANL `auth.txt` and `redteam.txt` in `DeepCASE/example/data/lanl`.
- `exp1-data/vocabulary.json` (copied from Phase 1), mapping event categories to integer IDs.
- `exp1-data/predictions_matched.csv` (copied from Phase 2), identifying the exact validation events.
  Its old prediction scores are not used to build graph features.

Use `--auth`, `--redteam`, `--vocabulary`, and `--predictions` to override these
paths. GCC must be installed in addition to the Python dependencies. The
local `graph_generation/phase3_filter.c` accelerates filtering;
`graph_generation/graph_builder.py` contains the
readable Python graph construction. No old experiment runner is imported.
This is a builder from raw logs plus the saved vocabulary/event selection,
not a fresh selection of a new dataset.

### How the graphs are made

1. Keep remote `LogOn` events between distinct, known source/destination hosts.
2. Encode each event's authentication type, logon type, orientation, result,
   and whether source/destination users differ. PAD is 0; unknown categories
   are 1. Host IDs and Red Team labels are not category features.
3. For a target at time `t`, use only history in `[t - 300, t)`. All events
   at time `t` are delayed until snapshots at that timestamp have been built.
4. Include the source and destination hosts and up to four incoming and four
   outgoing neighbors per endpoint. Keep at most 64 directed historical edges.
5. Store up to 20 outgoing event tokens per host, with right-side zero padding.
   `data.py` selects the most recent 10 tokens for the winning model.
6. Uniformly reservoir-sample 45,000 targets before time 118,080 for training
   and 5,000 targets in `[118080, 147600)` for calibration. All eligible history
   events update the graph, including events not selected as training targets.
7. Build the selected development-validation graphs from time 147,600 through
   1,072,594 inclusive. Verify their identifiers and Red Team labels against
   the raw files. This local cache excludes later evaluation targets.

The saved dictionary has these entries:

| Key | Contents |
|---|---|
| `fit` | Training tuples: `(original_line_number, timestamp, graph)` |
| `calibration` | Calibration tuples with the same structure |
| `test` | Development-validation graphs; historical key retained for loader compatibility |
| `records` | Metadata and evaluation labels aligned with `test` |
| `vocabulary` | Event category string → integer token |
| `signature` | Input/source hashes, time boundaries, seed, and sampling settings |
| `audit` | Scan counts, eligible sampling populations, and build duration |

Unlike the original shared cache, this generated cache contains only the
2,163 development targets under `test`, rather than all 10,702 evaluation
targets. The existing loader accepts both layouts.

Each graph is a PyTorch Geometric `Data` object. For `N` hosts and `E` edges:

| Field | Shape | Meaning |
|---|---|---|
| `sequence` | `N × 20` | Padded historical event category IDs for the GRU |
| `lengths` | `N` | Number of real tokens per host |
| `x` | `N × 4` | Log-scaled outgoing/incoming event counts and distinct neighbor counts |
| `edge_index` | `2 × E` | Directed source/destination node indices for GraphSAGE |
| `edge_attr` | `E × 4` | Historical pair statistics, saved but unused by this GraphSAGE model |
| `edge_weight` | `E` | Historical pair event counts, also unused by this model |
| `target_index` | `2 × 1` | Source and destination node indices of the target event |
| `target_attr` | `1 × 4` | Historical statistics for the target host pair |
| `y` | `1` | Observed event category, **not** the attack label |
| `sample_position` | `1` | Position used to align scores with samples |

The four pair statistics are log(1 + event count), log(1 + distinct user
count), failure fraction, and time since the last event divided by 300.
The model predicts category `y` from history. The interpreter later compares
learned context vectors; Red Team labels tune its validation threshold.

To inspect a trusted local cache without training:

```python
import torch

cache = torch.load(
    "exp1-data/graph_cache/graphs.pt", map_location="cpu", weights_only=False
)
print(cache.keys())
line_number, timestamp, graph = cache["fit"][0]
print(line_number, timestamp)
print(graph)  # Names and tensor shapes
print(graph.sequence)  # Host event histories
print(graph.edge_index)  # Historical host connections
print(graph.y)  # Target event category
print(cache["records"][0])  # Validation metadata and label
```

Output:
```python
>>> print(cache.keys())
dict_keys(['signature', 'vocabulary', 'records', 'test', 'fit', 'calibration', 'audit'])
>>> line_number, timestamp, graph = cache["fit"][0]
>>> print(line_number, timestamp)
754 2
>>> print(graph)                 # Names and tensor shapes
Data(x=[3, 4], edge_index=[2, 1], edge_attr=[1, 4], y=[1], num_nodes=3, sequence=[3, 20], lengths=[3], edge_weight=[1], target_index=[2, 1], target_attr=[1, 4], sample_position=[1])
>>> print(graph.sequence)        # Host event histories
tensor([[3, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]])
>>> print(graph.edge_index)      # Historical host connections
tensor([[0],
        [2]])
>>> print(graph.y)               # Target event category
tensor([3])
>>> print(cache["records"][0])  # Validation metadata and label
{'input_line': '28964202', 'timestamp': '147609', 'source_user': 'C1617$@DOM1', 'source_computer': 'C1618', 'destination_computer': 'C101', 'event_category_id': '3', 'redteam_match_for_evaluation': '0', 'gnn_surprise': '0.03423679', 'gnn_review_request': '0', 'phase1_interpreter_score': '0', 'phase1_review_request': '0'}
```

## Plot saved results

From this folder, install the optional plotting dependency and generate a report:

```bash
python -m pip install -e '.[plots]'
python -m deepcase.plot_results --run runs/epochs30
```

This reads `metrics.json` and writes `results.md`, `results.png`, and
`results.svg` inside the run directory. It does not train or change model
weights. The figure shows training/calibration NLL and the development
confusion matrix.

## Evaluate the saved model on later events

See [test_validation/README.md](test_validation/README.md) for raw-log graph
extraction and frozen-model evaluation with `runs/epochs30`. From this folder:

```bash
python -m deepcase.test_validation.evaluate
```

This uses the saved model and interpreter without training or threshold tuning.
Results go to `test_validation/results`, including per-event alert decisions and
a Markdown report. Use a fresh `--output` directory for subsequent runs.

## Classification API and web dashboard

- [api/README.md](../api/README.md): FastAPI installation, server commands, endpoints, and tests.
- [web/README.md](../web/README.md): React/TypeScript installation, development server, and production build.

Run the API and web app in separate terminals. The dashboard reads the saved
later-event predictions and displays TP/FN/FP/TN outcome groups, target host-pair
summaries, and searchable event details. These are evaluation outcome groups,
not learned clusters. It never retrains or modifies saved results.

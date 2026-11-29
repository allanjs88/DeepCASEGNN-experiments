# DeepCASE model and data pipeline

This folder owns all machine-learning code, prepared inputs, and model outputs.
`api/` and `web/` are sibling applications that display its saved results.

**Run the commands below from this component directory:**

```bash
cd /home/allanmurillo/Documents/src/deepcase/DeepCASE-GNN/Tests/deepcase-test-exp1/deepcase-gnn-exp1
source .venv/bin/activate
```

## Install

The component has its own `.venv` and `pyproject.toml`. To refresh its editable installation:

```bash
python -m pip install -e . --no-deps
```

For a new environment (Python 3.12 is the tested version):

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e '.[plots]'
```

The local `pyproject.toml` describes the package and dependencies. GCC is required
for raw-log extraction. Raw LANL inputs remain outside this folder, at
`DeepCASE/example/data/lanl` in the main repository.

## Components

| File/folder | What it does |
|---|---|
| `main.py` | Loads prepared graphs, trains, builds interpreter references, tunes the development threshold, saves results |
| `model.py` | `DeepCASE` training loop, calibration loss, early stopping, best-epoch restoration; formerly the top-level `deepcase.py` |
| `context_builder.py` | GRU encodes host history, two GraphSAGE layers combine neighbors, prediction head predicts event category |
| `interpreter.py` | Standardizes context vectors and measures distance to the fifth reference neighbor of the same category |
| `data.py` | Loads cached graphs and selects the latest ten context tokens per host |
| `graph_generation/` | Builds graphs from raw history and saves the training/calibration/development cache |
| `test_validation/` | Loads frozen weights and interpreter; evaluates later events with no retraining or threshold tuning |
| `plot_results.py` | Reads metrics and creates Markdown, PNG, and SVG reports |
| `exp1-data/` | Saved vocabulary, selected evaluation events, and input graph cache |
| `runs/` | Saved model weights, interpreter references, prediction arrays, and training reports |

## Train

```bash
python -m deepcase.main --epochs 30 --output runs/new_run
```

Default cache: `exp1-data/graph_cache/graphs.pt`.
Default output without `--output`: `runs/simple` (existing output can
be overwritten; choose a new directory to preserve a previous run).
Training starts from scratch. It stops after three epochs without improvement
in calibration NLL, restores the best weights, and then fits the interpreter.
The epoch count is an upper limit. No attacks are used as neural training targets.

The preserved Phase 3 winner uses context 10, hidden size 64, two GraphSAGE
layers, Adam at 0.003, batch size 128, and seed 7. Development labels tune the
alert threshold, so development F1 is not an independent evaluation result.

## Generate graphs only when needed

```bash
python -m deepcase.graph_generation.generate_graphs --output exp1-data/graph_cache_new
python -m deepcase.main --cache exp1-data/graph_cache_new/graphs.pt --output runs/new_cache_run
```

This scans the raw auth file and uses the saved vocabulary and event selection.
The generator refuses an existing output directory. It builds causal history
from `[t-300, t)`, excluding the target and every same-timestamp event.
See [input-data documentation](exp1-data/README.md) for the CSV/JSON meanings.

## Evaluate an existing model

```bash
python -m deepcase.test_validation.evaluate \
  --model-dir runs/epochs30 \
  --output test_validation/results_repeat
```

This is another raw-log scan, not training. Both `model.pt` and `interpreter.npz`
from the same run are needed. See [evaluation README](test_validation/README.md).
Existing results remain at `test_validation/results` and feed the API.
The 8,539-event later evaluation reproduces 304 TP, 46 FN, 201 FP, 7,988 TN,
and 71.11% F1. The development result is 93.31% F1 on a different 2,163-event set.

## Generate a training report

```bash
python -m pip install -e '.[plots]'
python -m deepcase.plot_results --run runs/epochs30
```

Writes `results.md`, `results.png`, and `results.svg` in the specified run.
This reads saved metrics and does not train or change weights.

## Tests and further explanations

```bash
python -m unittest deepcase.graph_generation.test_generate_graphs deepcase.test_validation.test_evaluate -v
```

- [Pipeline explanation](process.md)
- [Detailed experiment notes](EXPERIMENT_GUIDE.md)
- [Input file explanations](exp1-data/README.md)
- [Root project guide](../README.md)

Historical reports and cache signatures retain paths/hashes from their original
runs. Moving the files does not change their numerical results. Future runs
record the new paths and source hashes.

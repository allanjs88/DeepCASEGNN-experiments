# DeepCASE results API

Read-only FastAPI service for the saved evaluation classifications. It reads
`deepcase-gnn-exp1/test_validation/results/predictions.csv`, not model weights or raw LANL logs.
The API never trains, tunes thresholds, or changes your saved results.

## Install and run (terminal 1)

```bash
cd /home/allanmurillo/Documents/src/deepcase/DeepCASE-GNN/Tests/deepcase-test-exp1/api
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

Open interactive API docs at <http://127.0.0.1:8000/docs>.
Keep this terminal running while the frontend is open. Press Ctrl+C to stop.

To view another evaluation directory with the same `predictions.csv` schema:

```bash
DEEPCASE_RESULTS_DIR=/absolute/path/to/evaluation/results \
  python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

Training folders such as `deepcase-gnn-exp1/runs/epochs30` contain `validation.npz` rather than
this CSV format, so they cannot be used directly with this API.

## Endpoints and examples

```bash
curl http://127.0.0.1:8000/api/health
curl http://127.0.0.1:8000/api/summary
curl 'http://127.0.0.1:8000/api/events?outcome=TP&limit=25&offset=0'
curl 'http://127.0.0.1:8000/api/events?search=C17693'
curl http://127.0.0.1:8000/api/events/206208792
curl 'http://127.0.0.1:8000/api/connections?outcome=FN'
```

`/api/events` supports outcome filtering, host/user/auth-row search, and pagination
(maximum page size 100). `/api/connections` returns the eight most frequent target
host pairs. Summary metrics are calculated from the prediction rows themselves.
The service reloads the CSV when its modification time or size changes.

## What groups mean

| Group | Recorded label | Saved model decision |
|---|---|---|
| TP: detected attacks | Red Team match | Alert |
| FN: missed attacks | Red Team match | No alert |
| FP: false alerts | No Red Team match | Alert |
| TN: nonmatches without alerts | No Red Team match | No alert |

These are outcome groups, not learned DBSCAN clusters. This model uses a
nearest-neighbor novelty interpreter. Host pair summaries describe classified
target events, not the historical graph edges used as model inputs.
Nonmatches are not confirmed benign events. This is the historical later-event
sample from the same campaign; precision/F1 depend on its sampling.

The service is intended for local use and has no authentication. It binds to
loopback by default. The web dev server proxies `/api` to it, so no permissive
cross-origin policy is necessary. Do not expose host/account data publicly.

## Tests

From the `api` directory with the environment activated:

```bash
python -m unittest api.test_api -v
```

This component has its own `pyproject.toml` and `.venv`. It requires no PyTorch
or model package installation. It reads the sibling component’s saved CSV
through its configured path; `DEEPCASE_RESULTS_DIR` can point elsewhere.

## Hybrid interpreter clusters

The default UI tab now displays actual DBSCAN clusters from `deepcase/runs/hybrid`.
The old outcome view remains available as **GNN exp1 outcomes**. Select a cluster
to see member events, confidence, Red Team labels, and attention over source-host
history. Group -1 means DBSCAN noise or low confidence, not a maliciousness label.

API routes: `/api/clusters` and `/api/clusters/{cluster_id}/events` (supports
`search`, `offset`, and `limit`). `DEEPCASE_CLUSTERS_DIR` selects another hybrid
run; `DEEPCASE_RESULTS_DIR` separately selects an old GNN evaluation directory.
Restart the API after changing those environment variables. Missing cluster
artifacts produce a clear error; they are never replaced with invented data.


### Event graph explorer

Click an auth row in a hybrid cluster to view its historical host graph. Gray arrows represent prior connections in the 300-second window; the dashed orange arrow represents the target event. Select a host to inspect its sequence (oldest to newest, followed by padding). Token 0 is padding. Optimized attention is shown separately for the source host only.

These are the saved model inputs, including the context-length crop. Neighbor names and individual history timestamps are absent from the existing cache, so neighbors use snapshot-local anonymous labels. Graphs are bounded snapshots, not the entire network.

New training runs export `graph_views.json` automatically. To export an existing run **without training**, run from `deepcase/`:

```bash
source .venv/bin/activate
python -m hybrid_deepcase.export_graphs --run runs/hybrid_epochs30
```

The API serves `/api/graphs/{input_line}` from the run selected by `DEEPCASE_CLUSTERS_DIR`. It reads JSON and does not require PyTorch. Restart the API after updating its code and refresh the web page. Both `runs/hybrid` and `runs/hybrid_epochs30` have been exported.

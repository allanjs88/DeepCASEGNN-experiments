# DeepCASE experiments and review UI

| Component | Purpose |
|---|---|
| [deepcase-gnn-exp1](deepcase-gnn-exp1/README.md) | Preserved Phase 3 GRU/GraphSAGE nearest-neighbor classifier and all saved data/results |
| [deepcase](deepcase/README.md) | New hybrid GRU/GraphSAGE + original attention decoders + original DBSCAN interpreter grouping |
| [api](api/README.md) | Independent FastAPI service for outcome groups and interpreter clusters |
| [web](web/README.md) | React/TypeScript UI with separate experiment views |

Each Python component has its own `.venv` and `pyproject.toml`. Do not combine
model environments: the preserved package is named `deepcase`, while the new
package is named `hybrid_deepcase`. Web dependencies stay in `web/node_modules`.

## Train and cluster the hybrid

```bash
cd /home/allanmurillo/Documents/src/deepcase/DeepCASE-GNN/Tests/deepcase-test-exp1/deepcase
source .venv/bin/activate
python -m hybrid_deepcase.main --output runs/hybrid_new
```

The saved default run `deepcase/runs/hybrid` supplies the UI. Existing outputs
are never overwritten. The new component reads the old graph cache; it does
not reuse the old classifier weights. Its README documents all adaptations.

## Open the UI

Terminal 1:

```bash
cd /home/allanmurillo/Documents/src/deepcase/DeepCASE-GNN/Tests/deepcase-test-exp1/api
source .venv/bin/activate
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

Terminal 2:

```bash
cd /home/allanmurillo/Documents/src/deepcase/DeepCASE-GNN/Tests/deepcase-test-exp1/web
pnpm dev
```

Open <http://127.0.0.1:5173>. The default tab shows actual DBSCAN cluster IDs and
member attention. The GNN exp1 tab shows the original TP/FN/FP/TN outcome groups.
Red Team counts are label overlays, not automatic maliciousness assignments.

The original experiment remains runnable from `deepcase-gnn-exp1`:

```bash
source .venv/bin/activate
python -m deepcase.main --epochs 30 --output runs/new_run
```

If an old terminal has an environment activated before the rename, deactivate
it and activate the environment using its new path. Restart the API to use
updated default result paths. No raw LANL data or saved model weights were changed.

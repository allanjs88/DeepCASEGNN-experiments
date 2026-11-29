# DeepCASE classification explorer

React + TypeScript dashboard backed by the local FastAPI service. It displays
live API data, not hardcoded experiment metrics.

Features: summary metrics, four selectable outcome groups, proportional group
bar, top target host pairs, searchable/paginated event table, and event details.
Loading, empty-result, and API-error states are included. Works at desktop and
mobile widths. No model training or inference is launched by the UI.

## Start the API first (terminal 1)

Follow [../api/README.md](../api/README.md). The API must be running on port 8000.

## Install and start the web app (terminal 2)

Use Node.js 22 or 24 and pnpm. If pnpm is not installed, install it with your
Node package manager (`npm install --global pnpm`). Then:

```bash
cd /home/allanmurillo/Documents/src/deepcase/DeepCASE-GNN/Tests/deepcase-test-exp1/web
pnpm install
pnpm dev
```

Open <http://127.0.0.1:5173>. Keep both terminals running. Press Ctrl+C in each
to stop. Port 5173 is fixed; if occupied, stop the other process or edit the
port in `vite.config.ts`.

Alternatively, with npm installed:

```bash
npm install
npm run dev
```

Choose one package manager for ongoing work; the checked-in pnpm lockfile is
used by the verified pnpm build.

## Build and preview

```bash
pnpm build
pnpm preview
```

Open the local URL printed by preview (usually <http://127.0.0.1:4173>).
The API must remain running. Both Vite dev and preview proxy `/api` requests
to `http://127.0.0.1:8000`; change that address in `vite.config.ts` if necessary.
A plain static host for `dist/` would need its own `/api` reverse proxy.

## Using the dashboard

1. Select TP, FN, FP, or TN to filter outcome groups; choose All events to reset.
2. Search by source/destination computer, source user, or original auth row.
3. Use Previous/Next to page through results.
4. Select an auth row to inspect its raw label, score, and alert decision.
5. Refresh data after changing the backend's saved results.

Outcome groups require evaluation labels. They are not learned clusters. Top
connections follow the selected outcome but intentionally ignore text search.
The confusion labels describe known Red Team matches, not proof of benign or
malicious behavior for every event. The page states these limits explicitly.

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

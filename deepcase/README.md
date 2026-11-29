# Hybrid DeepCASE: GRU + GraphSAGE + attention + DBSCAN

This is a **new architecture experiment**, implementing the hybrid direction in
the supplied diagram. The earlier nearest-neighbor experiment is preserved in
`../deepcase-gnn-exp1`. Its weights and results are not used as hybrid weights.

## What each stage means

1. **GRU:** summarizes each computer's recent event history (up to 10 tokens in
   the previous 300 seconds).
2. **GraphSAGE:** exchanges information between hosts connected in the historical
   graph. Both source and destination representations plus target-pair statistics
   initialize the attention decoder.
3. **Attention encoder/decoder:** the original DeepCASE attention decoder produces
   weights over the source host's history. The original event decoder predicts
   the target category from the weighted one-hot event tokens. Training uses NLL.
4. **Interpreter:** optimize attention for the observed category, reject contexts
   below the confidence cutoff, sum attention by event token, and group similar
   vectors with the original category-specific DBSCAN implementation (L1 distance).
5. **Analyst review:** the UI shows each cluster and its members, attention, and
   Red Team matches. It does not automatically assign maliciousness to a cluster.

## Which original code is used?

`hybrid_deepcase/original/` contains copies of the repository's original
`DeepCASE/deepcase/context_builder` and `interpreter` modules. The original MIT
license and file hashes are included. Original `Interpreter.cluster`,
`Interpreter.vectorize`, and `Cluster.dbscan` execute unchanged. The attention
and event decoder classes are also reused unchanged.

The hybrid model and `GraphInterpreter.attended_context` are explicit adapters:

- GraphSAGE initializes attention using the target host pair, not just a GRU
  sequence state.
- Interpreter inputs are unique graph IDs, which the adapter resolves to source
  history tokens. Identical sequences on different graphs are not deduplicated.
- Attention query uses the original optimization schedule (Adam 0.1, first
  iteration on raw attention, later softmax; accept only improved confidence),
  while holding neural weights fixed.
- Clustering still operates on **attention-weighted event-token vectors**, not
  directly on GraphSAGE embeddings. Optimization may reduce dependence on the
  graph-based initialization. A GNN contribution claim needs ablation testing.
- Padding is retained in vectorization as in the original interpreter.

This is not an unchanged reproduction of original DeepCASE, which has no GNN,
and it is not the Phase 3 nearest-neighbor classifier. Cluster IDs are not TP/FN/
FP/TN labels. The original manual scoring/automatic prediction methods remain in
the vendored code but are not invoked by this review pipeline. Analyst labeling
and a separate later-event cluster-scoring evaluation are future work.

## Run independently

```bash
cd /home/allanmurillo/Documents/src/deepcase/DeepCASE-GNN/Tests/deepcase-test-exp1/deepcase
source .venv/bin/activate
python -m hybrid_deepcase.main
```

For a fresh environment:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e .
```

Default output: `runs/hybrid`. It refuses existing output directories. Repeat:

```bash
python -m hybrid_deepcase.main --epochs 10 --output runs/hybrid_repeat
```

Options: `--cache`, `--output`, `--epochs`, `--iterations` (default 100), `--eps`
(default 0.1), `--min-samples` (5), `--confidence` (0.2). `--limit 128 --epochs 1`
is a smoke-training option, clearly flagged in exported metadata and the UI.

## Data and results

The default input is the existing graph cache at
`../deepcase-gnn-exp1/exp1-data/graph_cache/graphs.pt`, read-only. `--cache` can
point to another compatible local cache; no old Python package is imported.
Raw LANL files remain in their original location. No raw-log scan is needed here.

Weights are trained on 45,000 pre-attack graphs; 5,000 calibration graphs select
the best epoch with patience 3. The 2,163 development graphs are then clustered.
Red Team labels are only joined for display **after clustering**; they do not
train the model, tune cluster parameters, or assign cluster membership.

Files in each output directory:

- `model.pt`: newly trained hybrid weights and vocabulary.
- `clusters.csv`: per-event cluster ID, identifiers, confidence, context tokens,
  optimized attention, and Red Team label.
- `clusters.json`: group counts, configuration, history, source hashes, and caveats.
- `attention.npz`: aligned attention arrays, tokens, and cluster IDs.

Cluster **-1** combines DBSCAN noise and events below the confidence cutoff;
it is not an attack/benign category. Cluster IDs are specific to one run.
There is no attack precision/recall/F1 claimed for these unlabeled clusters.
The development set belongs to the previously studied campaign.

## View clusters

Start the API and web using their sibling READMEs. The web opens on
**Hybrid interpreter clusters**. The second tab keeps **GNN exp1 outcomes**.
The API defaults to this folder's `runs/hybrid`; change it with
`DEEPCASE_CLUSTERS_DIR=/absolute/path/to/another/run` when starting the API.

```bash
python -m unittest hybrid_deepcase.test_hybrid -v
```

The tests verify graph influence on initial attention, frozen weights during
query, normalized attention, original DBSCAN execution, and unclustered handling.


### Event graph explorer

Click an auth row in a hybrid cluster to view its historical host graph. Gray arrows represent prior connections in the 300-second window; the dashed orange arrow represents the target event. Select a host to inspect its sequence (oldest to newest, followed by padding). Token 0 is padding. Optimized attention is shown separately for the source host only.

These are the saved model inputs, including the context-length crop. Neighbor names and individual history timestamps are absent from the existing cache, so neighbors use snapshot-local anonymous labels. Graphs are bounded snapshots, not the entire network.

New training runs export `graph_views.json` automatically. To export an existing run **without training**, run from `deepcase/`:

```bash
source .venv/bin/activate
python -m hybrid_deepcase.export_graphs --run runs/hybrid_epochs30
```

The API serves `/api/graphs/{input_line}` from the run selected by `DEEPCASE_CLUSTERS_DIR`. It reads JSON and does not require PyTorch. Restart the API after updating its code and refresh the web page. Both `runs/hybrid` and `runs/hybrid_epochs30` have been exported.

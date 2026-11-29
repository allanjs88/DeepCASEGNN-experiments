"""Train the hybrid and export genuine original-interpreter DBSCAN groups."""

import argparse
import copy
import csv
import hashlib
import json
import random
from pathlib import Path

import numpy as np
import torch
from threadpoolctl import threadpool_limits
from torch.nn import functional as F
from torch_geometric.loader import DataLoader

from .data import GraphDataset
from .interpreter import GraphInterpreter
from .model import HybridContextBuilder

ROOT = Path(__file__).resolve().parents[1]


def nll(model, dataset):
    model.eval()
    total = count = 0
    with torch.no_grad():
        for graph in DataLoader(dataset, batch_size=128):
            total += float(F.nll_loss(model(graph), graph.y, reduction="sum"))
            count += graph.y.numel()
    return total / count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cache",
        type=Path,
        default=ROOT.parent / "deepcase-gnn-exp1/exp1-data/graph_cache/graphs.pt",
    )
    parser.add_argument("--output", type=Path, default=ROOT / "runs/hybrid")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument("--eps", type=float, default=0.1)
    parser.add_argument("--min-samples", type=int, default=5)
    parser.add_argument("--confidence", type=float, default=0.2)
    parser.add_argument(
        "--limit", type=int, help="Smoke test only: limit training/calibration rows"
    )
    args = parser.parse_args()
    if (
        args.epochs < 1
        or args.iterations < 0
        or args.eps <= 0
        or args.min_samples < 1
        or not 0 <= args.confidence <= 1
        or (args.limit is not None and args.limit < 1)
    ):
        parser.error("Invalid training/clustering parameters")
    output = args.output.resolve()
    if output.exists():
        parser.error("Choose a new output directory")
    torch.set_num_threads(2)
    torch.manual_seed(7)
    np.random.seed(7)
    random.seed(7)
    cache = torch.load(args.cache, map_location="cpu", weights_only=False)
    train = GraphDataset([g for _, _, g in cache["fit"]][: args.limit], 10)
    calibration = GraphDataset(
        [g for _, _, g in cache["calibration"]][: args.limit], 10
    )
    indices = [
        i for i, r in enumerate(cache["records"]) if int(r["timestamp"]) <= 1072594
    ]
    records = [cache["records"][i] for i in indices]
    development = GraphDataset([cache["test"][i] for i in indices], 10)
    model = HybridContextBuilder(len(cache["vocabulary"]))
    optimizer = torch.optim.Adam(model.parameters(), lr=0.003)
    loader = DataLoader(
        train, batch_size=128, shuffle=True, generator=torch.Generator().manual_seed(7)
    )
    best, epoch_best, state, history = float("inf"), 0, None, []
    output.mkdir(parents=True)
    for epoch in range(1, args.epochs + 1):
        model.train()
        total = count = 0
        for graph in loader:
            optimizer.zero_grad(set_to_none=True)
            loss = F.nll_loss(model(graph), graph.y)
            if not torch.isfinite(loss):
                raise RuntimeError("Nonfinite loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 5)
            optimizer.step()
            total += float(loss.detach()) * len(graph.y)
            count += len(graph.y)
        validation = nll(model, calibration)
        history.append(
            {
                "epoch": epoch,
                "training_nll": total / count,
                "calibration_nll": validation,
            }
        )
        print(
            f"Epoch {epoch}: train={total / count:.5f}, calibration={validation:.5f}",
            flush=True,
        )
        if validation < best:
            best, epoch_best, state = (
                validation,
                epoch,
                copy.deepcopy(model.state_dict()),
            )
        if epoch - epoch_best >= 3:
            break
    model.load_state_dict(state)
    model.eval()
    torch.save(
        {
            "state_dict": state,
            "vocabulary": cache["vocabulary"],
            "config": {"hidden": 64, "context": 10, "layers": 2},
            "best_epoch": epoch_best,
        },
        output / "model.pt",
    )
    interpreter = GraphInterpreter(
        model, development, args.eps, args.min_samples, args.confidence
    )
    ids = torch.arange(len(development)).reshape(-1, 1)
    targets = torch.tensor([int(g.y.item()) for g in development]).reshape(-1, 1)
    print(
        f"Optimizing attention and clustering {len(development)} development events...",
        flush=True,
    )
    with threadpool_limits(limits=2):
        clusters = interpreter.cluster(
            ids, targets, iterations=args.iterations, batch_size=128
        )
    fields = [
        "input_line",
        "timestamp",
        "source_user",
        "source_computer",
        "destination_computer",
        "event_category_id",
        "redteam_match_for_evaluation",
    ]
    with (output / "clusters.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=fields
            + ["cluster_id", "confidence", "context_tokens", "attention"],
        )
        writer.writeheader()
        for i, r in enumerate(records):
            writer.writerow(
                {
                    **{k: r[k] for k in fields},
                    "cluster_id": int(clusters[i]),
                    "confidence": float(interpreter.last_confidence[i]),
                    "context_tokens": json.dumps(interpreter.last_tokens[i].tolist()),
                    "attention": json.dumps(interpreter.last_attention[i].tolist()),
                }
            )
    groups = []
    for cluster_id in sorted(set(clusters.tolist())):
        members = np.flatnonzero(clusters == cluster_id)
        groups.append(
            {
                "id": int(cluster_id),
                "count": len(members),
                "redteam_matches": sum(
                    int(records[i]["redteam_match_for_evaluation"]) for i in members
                ),
                "categories": sorted(
                    {int(records[i]["event_category_id"]) for i in members}
                ),
            }
        )
    report = {
        "architecture": "GRU + GraphSAGE + attention + original DBSCAN",
        "events": len(records),
        "best_epoch": epoch_best,
        "history": history,
        "eps": args.eps,
        "min_samples": args.min_samples,
        "confidence_threshold": args.confidence,
        "iterations": args.iterations,
        "groups": groups,
        "smoke_run": args.limit is not None,
        "source_cache": str(args.cache.resolve()),
        "source_hashes": {
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (ROOT / "hybrid_deepcase").rglob("*.py")
        },
        "note": "Development clustering for analyst review. Red Team labels are display-only; clusters have not been assigned maliciousness scores. Cluster -1 combines noise and low-confidence events.",
    }
    (output / "clusters.json").write_text(json.dumps(report, indent=2) + "\n")
    np.savez_compressed(
        output / "attention.npz",
        attention=interpreter.last_attention.numpy(),
        tokens=interpreter.last_tokens.numpy(),
        cluster_ids=clusters,
    )
    from .export_graphs import export_graphs

    export_graphs(output, args.cache)
    print(
        json.dumps(
            {
                "events": len(records),
                "clusters": sum(g["id"] >= 0 for g in groups),
                "unclustered": int((clusters < 0).sum()),
            },
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()

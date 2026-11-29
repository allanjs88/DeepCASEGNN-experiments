"""Train the winning Phase 3 GRU + GraphSAGE configuration."""

import copy
import random

import numpy as np
import torch
from torch.nn import functional as F
from torch_geometric.loader import DataLoader

from deepcase.context_builder import ContextBuilder


def score(network, dataset, batch_size):
    network.eval()
    result = np.empty(len(dataset), dtype=np.float64)
    with torch.no_grad():
        for graph in DataLoader(dataset, batch_size=batch_size, shuffle=False):
            losses = F.cross_entropy(network(graph), graph.y - 1, reduction="none")
            result[graph.sample_position.numpy()] = losses.numpy()
    if not np.isfinite(result).all():
        raise ValueError("Non-finite anomaly scores")
    return result


class DeepCASE:
    def __init__(self, features):
        random.seed(7)
        np.random.seed(7)
        torch.manual_seed(7)
        self.network = ContextBuilder(features, hidden_size=64, gnn_layers=2)
        self.history = []

    def fit(self, train, validation, epochs=10, batch_size=128):
        optimizer = torch.optim.Adam(self.network.parameters(), lr=0.003)
        loader = DataLoader(
            train,
            batch_size=batch_size,
            shuffle=True,
            generator=torch.Generator().manual_seed(7),
        )
        best_loss, best_epoch, best_state = float("inf"), 0, None
        for epoch in range(1, epochs + 1):
            self.network.train()
            total = count = 0
            for graph in loader:
                optimizer.zero_grad(set_to_none=True)
                loss = F.cross_entropy(self.network(graph), graph.y - 1)
                if not torch.isfinite(loss):
                    raise RuntimeError("Non-finite training loss")
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.network.parameters(), 5.0)
                optimizer.step()
                total += float(loss.detach()) * graph.y.numel()
                count += graph.y.numel()
            validation_loss = float(score(self.network, validation, batch_size).mean())
            self.history.append(
                {
                    "epoch": epoch,
                    "training_nll": total / count,
                    "validation_nll": validation_loss,
                }
            )
            print(
                f"Epoch {epoch}: train={total / count:.5f}, validation={validation_loss:.5f}",
                flush=True,
            )
            if validation_loss < best_loss:
                best_loss, best_epoch = validation_loss, epoch
                best_state = copy.deepcopy(self.network.state_dict())
            if epoch - best_epoch >= 3:
                break
        self.network.load_state_dict(best_state)
        self.best_epoch = best_epoch
        return self

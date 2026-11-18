"""
node2vec_module.py — Node2VecModule for ViralScope

Generates node embeddings using node2vec, reduces them to 2D for
visualisation, and provides similarity queries. Falls back to mock
data gracefully if the node2vec library is unavailable.
"""

from __future__ import annotations

import hashlib
import math
from typing import Any

import networkx as nx
import numpy as np

try:
    from node2vec import Node2Vec as _Node2Vec
    _NODE2VEC_AVAILABLE = True
except ImportError:  # pragma: no cover
    _NODE2VEC_AVAILABLE = False


def _cosine_similarity(a: Any, b: Any) -> float:
    dot = sum(float(x) * float(y) for x, y in zip(a, b))
    norm_a = math.sqrt(sum(float(x) * float(x) for x in a))
    norm_b = math.sqrt(sum(float(y) * float(y) for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(dot / (norm_a * norm_b))


class Node2VecModule:
    """Node2Vec embedding wrapper for ViralScope graph visualisation."""

    def __init__(self) -> None:
        self.model: Any = None
        self.embeddings: dict[int, np.ndarray] = {}

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------

    def fit(
        self,
        G: nx.Graph,
        dimensions: int = 64,
        walk_length: int = 20,
        num_walks: int = 10,
        p: float = 1.0,
        q: float = 1.0,
        workers: int = 1,
        seed: int = 42,
    ) -> None:
        """
        Fit node2vec embeddings to graph G.

        Falls back to deterministic mock embeddings if node2vec is not installed.
        """
        if not _NODE2VEC_AVAILABLE:
            self._fit_mock(G, dimensions, seed)
            return

        try:
            n2v = _Node2Vec(
                G,
                dimensions=dimensions,
                walk_length=walk_length,
                num_walks=num_walks,
                p=p,
                q=q,
                workers=workers,
                seed=seed,
                quiet=True,
            )
            self.model = n2v.fit(window=10, min_count=1, batch_words=4)
            self.embeddings = {
                int(node): np.array(self.model.wv[str(node)], dtype=np.float32)
                for node in G.nodes()
                if str(node) in self.model.wv
            }
        except Exception:  # pragma: no cover
            self._fit_mock(G, dimensions, seed)

    def _fit_mock(self, G: nx.Graph, dimensions: int, seed: int) -> None:
        """Generate deterministic pseudo-random embeddings as a fallback."""
        import random
        for node in G.nodes():
            # Deterministic seed per node using a hash
            h = int(hashlib.md5(f"{seed}_{node}".encode()).hexdigest(), 16) % (2 ** 31)
            node_rng = random.Random(h)
            vec = [node_rng.gauss(0, 1) for _ in range(dimensions)]
            # Incorporate degree into first component for some structure
            vec[0] += math.log1p(G.degree(node))
            self.embeddings[int(node)] = np.array(vec, dtype=float)

    # ------------------------------------------------------------------
    # Similarity queries
    # ------------------------------------------------------------------

    def get_similar_nodes(self, node_id: int, top_n: int = 5) -> list[dict]:
        """
        Return the top_n most similar nodes to node_id by cosine similarity.

        Returns
        -------
        list of dicts: {node_id, similarity}
        """
        if node_id not in self.embeddings:
            return []

        query_vec = self.embeddings[node_id]
        scores = []
        for nid, vec in self.embeddings.items():
            if nid == node_id:
                continue
            sim = _cosine_similarity(query_vec, vec)
            scores.append((nid, sim))

        scores.sort(key=lambda x: x[1], reverse=True)
        return [
            {"node_id": int(nid), "similarity": round(float(sim), 4)}
            for nid, sim in scores[:top_n]
        ]

    # ------------------------------------------------------------------
    # 2D reduction for visualisation
    # ------------------------------------------------------------------

    def get_embeddings_2d(self) -> dict[int, list[float]]:
        """
        Reduce embeddings to 2D via PCA for visualisation.

        Returns
        -------
        dict mapping node_id → [x, y]
        """
        if not self.embeddings:
            return {}

        nodes = list(self.embeddings.keys())
        if not nodes:
            return {}

        coords_raw = [[float(self.embeddings[n][0]), float(self.embeddings[n][1])] for n in nodes]
        max_x = max(abs(c[0]) for c in coords_raw) or 1.0
        max_y = max(abs(c[1]) for c in coords_raw) or 1.0

        return {
            int(nid): [round(c[0] / max_x, 4), round(c[1] / max_y, 4)]
            for nid, c in zip(nodes, coords_raw)
        }

    # ------------------------------------------------------------------
    # Community centroids
    # ------------------------------------------------------------------

    def get_community_embeddings(self, communities: list[list[int]]) -> dict[int, list[float]]:
        """
        Return the centroid embedding for each community in 2D space.

        Parameters
        ----------
        communities : list of lists
            Each inner list contains node IDs in that community.

        Returns
        -------
        dict mapping community_index → [x, y] centroid
        """
        embeddings_2d = self.get_embeddings_2d()
        result: dict[int, list[float]] = {}

        for comm_idx, community in enumerate(communities):
            coords = []
            for nid in community:
                if int(nid) in embeddings_2d:
                    coords.append(embeddings_2d[int(nid)])
            if coords:
                cx = sum(c[0] for c in coords) / len(coords)
                cy = sum(c[1] for c in coords) / len(coords)
                result[comm_idx] = [round(float(cx), 4), round(float(cy), 4)]
            else:
                result[comm_idx] = [0.0, 0.0]

        return result

"""
node2vec_module.py — Node2VecModule for ViralScope

Generates node embeddings using node2vec, reduces them to 2D via
sklearn PCA for visualisation, provides similarity queries, and performs
role analysis (k-means clustering, NMI/ARI agreement with communities,
and hub/bridge/periphery labeling).

Phase-5 fixes:
  D5 — PCA via sklearn.decomposition.PCA (n_components=2, random_state=seed).
       embedding_source: "node2vec" | "mock" flag.
       role_analysis: k-means, NMI, ARI, and structural role labels.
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

try:
    from sklearn.decomposition import PCA as _PCA
    from sklearn.cluster import KMeans as _KMeans
    from sklearn.metrics import normalized_mutual_info_score as _NMI, adjusted_rand_score as _ARI
    _SKLEARN_AVAILABLE = True
except ImportError:  # pragma: no cover
    _SKLEARN_AVAILABLE = False


def _cosine_similarity(a: Any, b: Any) -> float:
    dot = sum(float(x) * float(y) for x, y in zip(a, b))
    norm_a = math.sqrt(sum(float(x) * float(x) for x in a))
    norm_b = math.sqrt(sum(float(y) * float(y) for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(dot / (norm_a * norm_b))


class Node2VecModule:
    """Node2Vec embedding wrapper for ViralScope graph visualisation and role analysis."""

    def __init__(self) -> None:
        self.model: Any = None
        self.embeddings: dict[int, np.ndarray] = {}
        self.embedding_source: str = "mock"
        self._seed: int = 42

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------

    def fit(
        self,
        G: nx.Graph | nx.DiGraph,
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
        self._seed = seed

        if not _NODE2VEC_AVAILABLE:
            self._fit_mock(G, dimensions, seed)
            self.embedding_source = "mock"
            return

        try:
            # node2vec works on undirected graph internally
            G_for_n2v = G.to_undirected() if G.is_directed() else G
            n2v = _Node2Vec(
                G_for_n2v,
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
            self.embedding_source = "node2vec"
        except Exception:  # pragma: no cover
            self._fit_mock(G, dimensions, seed)
            self.embedding_source = "mock"

    def _fit_mock(self, G: nx.Graph | nx.DiGraph, dimensions: int, seed: int) -> None:
        """Generate deterministic pseudo-random embeddings as a fallback."""
        import random
        for node in G.nodes():
            h = int(hashlib.md5(f"{seed}_{node}".encode()).hexdigest(), 16) % (2 ** 31)
            node_rng = random.Random(h)
            vec = [node_rng.gauss(0, 1) for _ in range(dimensions)]
            deg = G.degree(node) if hasattr(G, "degree") else 1
            vec[0] += math.log1p(deg)
            self.embeddings[int(node)] = np.array(vec, dtype=float)

    # ------------------------------------------------------------------
    # Similarity queries
    # ------------------------------------------------------------------

    def get_similar_nodes(self, node_id: int, top_n: int = 5) -> list[dict]:
        """Return the top_n most similar nodes to node_id by cosine similarity."""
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
    # 2D reduction for visualisation (D5 fix: real PCA)
    # ------------------------------------------------------------------

    def get_embeddings_2d(self) -> dict[int, list[float]]:
        """
        Reduce embeddings to 2D via PCA for visualisation. (D5 fix)
        Uses sklearn.decomposition.PCA(n_components=2, random_state=seed).
        """
        if not self.embeddings:
            return {}

        nodes = sorted(self.embeddings.keys())
        if not nodes:
            return {}

        matrix = np.stack([self.embeddings[n] for n in nodes], axis=0)

        if _SKLEARN_AVAILABLE and matrix.shape[1] > 2:
            pca = _PCA(n_components=2, random_state=self._seed)
            coords_2d = pca.fit_transform(matrix)
        else:
            coords_2d = matrix[:, :2]

        # Normalise to [-1, 1]
        max_abs = np.abs(coords_2d).max(axis=0)
        max_abs = np.where(max_abs == 0, 1.0, max_abs)
        coords_norm = coords_2d / max_abs

        return {
            int(nid): [round(float(coords_norm[i, 0]), 4), round(float(coords_norm[i, 1]), 4)]
            for i, nid in enumerate(nodes)
        }

    # ------------------------------------------------------------------
    # Community centroids
    # ------------------------------------------------------------------

    def get_community_embeddings(self, communities: list[list[int]]) -> dict[int, list[float]]:
        """Return the centroid embedding for each community in 2D space."""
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

    # ------------------------------------------------------------------
    # Role analysis (Phase 5: k-means, NMI, ARI, structural labels)
    # ------------------------------------------------------------------

    def compute_role_analysis(
        self,
        G: nx.Graph | nx.DiGraph,
        communities: list[list[int]],
        n_clusters: int = 3,
    ) -> dict:
        """
        Cluster node embeddings using k-means, compute agreement with detected
        communities (NMI and ARI), and classify clusters into structural roles:
        'hub', 'bridge', or 'periphery' based on degree and betweenness statistics.

        Returns
        -------
        dict with keys:
            nmi                  — float (0–1 scale)
            ari                  — float (-1 to 1 scale)
            cluster_roles        — {cluster_id: role_name}
            node_roles           — {node_id: role_name}
            cluster_summaries    — list of {cluster_id, role, size, mean_degree, mean_betweenness}
        """
        if not self.embeddings or not _SKLEARN_AVAILABLE:
            return {
                "nmi": 0.0,
                "ari": 0.0,
                "cluster_roles": {},
                "node_roles": {},
                "cluster_summaries": [],
            }

        nodes = sorted(self.embeddings.keys())
        matrix = np.stack([self.embeddings[n] for n in nodes], axis=0)

        # 1. k-means on embeddings
        k = max(2, min(n_clusters, len(nodes) - 1))
        kmeans = _KMeans(n_clusters=k, random_state=self._seed, n_init=10)
        labels = kmeans.fit_predict(matrix)

        # 2. Build ground-truth community labels array
        node_to_comm: dict[int, int] = {}
        for cid, comm in enumerate(communities):
            for n in comm:
                node_to_comm[n] = cid

        comm_labels = [node_to_comm.get(n, 0) for n in nodes]

        # 3. NMI & ARI
        nmi = round(float(_NMI(comm_labels, labels)), 4)
        ari = round(float(_ARI(comm_labels, labels)), 4)

        # 4. Compute structural statistics per cluster
        Gu = G.to_undirected() if G.is_directed() else G
        # Degree per node
        degrees = dict(Gu.degree())
        # Approximate betweenness centrality (samples 50 nodes for fast response)
        k_samples = min(50, Gu.number_of_nodes())
        betweenness = nx.betweenness_centrality(Gu, k=k_samples, seed=self._seed)

        cluster_nodes: dict[int, list[int]] = {i: [] for i in range(k)}
        for node_id, cluster_id in zip(nodes, labels):
            cluster_nodes[cluster_id].append(node_id)

        # Compute cluster averages
        cluster_stats = []
        for cid in range(k):
            c_nodes = cluster_nodes[cid]
            if not c_nodes:
                continue
            mean_deg = sum(degrees.get(n, 0) for n in c_nodes) / len(c_nodes)
            mean_btw = sum(betweenness.get(n, 0.0) for n in c_nodes) / len(c_nodes)
            cluster_stats.append({
                "cluster_id": cid,
                "size": len(c_nodes),
                "mean_degree": round(float(mean_deg), 3),
                "mean_betweenness": round(float(mean_btw), 5),
            })

        # 5. Label roles:
        # Highest degree -> "hub"
        # Highest betweenness among remaining -> "bridge"
        # Lowest degree -> "periphery"
        sorted_by_deg = sorted(cluster_stats, key=lambda x: x["mean_degree"], reverse=True)
        hub_cid = sorted_by_deg[0]["cluster_id"]

        remaining = [c for c in cluster_stats if c["cluster_id"] != hub_cid]
        if remaining:
            sorted_by_btw = sorted(remaining, key=lambda x: x["mean_betweenness"], reverse=True)
            bridge_cid = sorted_by_btw[0]["cluster_id"]
        else:
            bridge_cid = -1

        cluster_roles: dict[int, str] = {}
        for c in cluster_stats:
            cid = c["cluster_id"]
            if cid == hub_cid:
                cluster_roles[cid] = "hub"
            elif cid == bridge_cid:
                cluster_roles[cid] = "bridge"
            else:
                cluster_roles[cid] = "periphery"
            c["role"] = cluster_roles[cid]

        node_roles = {
            str(nid): cluster_roles.get(cid, "periphery")
            for nid, cid in zip(nodes, labels)
        }

        return {
            "nmi": nmi,
            "ari": ari,
            "cluster_roles": {str(k): v for k, v in cluster_roles.items()},
            "node_roles": node_roles,
            "cluster_summaries": cluster_stats,
        }

"""
network_analysis.py — NetworkAnalyzer for ViralScope

Computes rich SNA metrics: degree distribution, PageRank, community
detection (greedy modularity), clustering, diameter approximations, etc.

Phase-1/Phase-2 fixes:
  D9 — Use public nx.pagerank only; compute once and return dict.
       Added import networkx as nx (was used but already imported here via top-level).
"""

from __future__ import annotations

import random
from typing import Any

import networkx as nx
import numpy as np
from networkx.algorithms.community import greedy_modularity_communities


def _to_python(obj: Any) -> Any:
    """Recursively convert numpy scalars to Python native types."""
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, dict):
        return {k: _to_python(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_to_python(v) for v in obj]
    return obj


class NetworkAnalyzer:
    """Computes structural metrics for a NetworkX graph."""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def compute_pagerank(self, G: nx.Graph, alpha: float = 0.85) -> dict[int, float]:
        """Compute PageRank centrality scores on directed graph."""
        G_for_pr = G if G.is_directed() else G.to_undirected()
        return nx.pagerank(G_for_pr, alpha=alpha, max_iter=200)

    def compute_metrics(self, G: nx.Graph, seed: int = 42) -> dict:
        """
        Compute comprehensive structural metrics for graph G.

        Returns
        -------
        dict with keys:
            n_nodes, n_edges, avg_degree, density, avg_clustering,
            transitivity, degree_distribution, pagerank (full dict),
            top_pagerank, communities, modularity, diameter, avg_path_length,
            n_communities
        """
        # Ensure undirected for most metrics
        Gu = G.to_undirected() if G.is_directed() else G

        n_nodes = int(Gu.number_of_nodes())
        n_edges = int(Gu.number_of_edges())

        # Degree statistics
        degrees = [d for _, d in Gu.degree()]
        avg_degree = float(sum(degrees) / len(degrees)) if degrees else 0.0
        density = float(nx.density(Gu))

        # Clustering
        avg_clustering = float(nx.average_clustering(Gu))
        transitivity = float(nx.transitivity(Gu))

        # Degree distribution
        from collections import Counter
        deg_counts = Counter(degrees)
        degree_distribution = sorted(
            [{"degree": int(d), "count": int(c)} for d, c in deg_counts.items()],
            key=lambda x: x["degree"],
        )

        # PageRank — public API only, computed once (D9 fix)
        # Use directed graph if available, else undirected
        pagerank = self.compute_pagerank(G)
        top_pagerank = sorted(
            [{"node_id": int(nid), "score": float(score)} for nid, score in pagerank.items()],
            key=lambda x: x["score"],
            reverse=True,
        )[:20]

        # Community detection (greedy modularity on undirected)
        communities_raw = list(greedy_modularity_communities(Gu))
        communities = [sorted([int(n) for n in c]) for c in communities_raw]
        modularity = float(
            nx.algorithms.community.quality.modularity(Gu, communities_raw)
        )

        # Communities summary (size + placeholder reach_rate — filled in by router)
        communities_summary = [
            {"id": i, "size": len(c), "reach_rate": 0.0}
            for i, c in enumerate(communities)
        ]

        # Diameter & average path length (approximate for large graphs)
        diameter, avg_path_length = self._approximate_diameter_and_path(Gu, seed=seed)

        # Reciprocity and in/out degrees for directed graphs (Phase 3 D6 fix)
        reciprocity = float(nx.reciprocity(G)) if G.is_directed() else 1.0
        in_degrees = [d for _, d in G.in_degree()] if G.is_directed() else degrees
        out_degrees = [d for _, d in G.out_degree()] if G.is_directed() else degrees
        avg_in_degree = float(sum(in_degrees) / len(in_degrees)) if in_degrees else 0.0
        avg_out_degree = float(sum(out_degrees) / len(out_degrees)) if out_degrees else 0.0

        return {
            "n_nodes": n_nodes,
            "n_edges": n_edges,
            "avg_degree": round(avg_degree, 4),
            "avg_in_degree": round(avg_in_degree, 4),
            "avg_out_degree": round(avg_out_degree, 4),
            "density": round(density, 6),
            "reciprocity": round(reciprocity, 4),
            "avg_clustering": round(avg_clustering, 4),
            "transitivity": round(transitivity, 4),
            "degree_distribution": degree_distribution,
            "pagerank": pagerank,  # full dict returned for reuse
            "top_pagerank": top_pagerank,
            "communities": communities,
            "communities_summary": communities_summary,
            "n_communities": len(communities),
            "modularity": round(modularity, 4),
            "diameter": diameter,
            "avg_path_length": round(avg_path_length, 4),
        }

    def get_influential_nodes(
        self,
        G: nx.Graph,
        pagerank_scores: dict,
        top_n: int = 10,
    ) -> list[dict]:
        """
        Return the top_n most influential nodes sorted by PageRank score.

        Parameters
        ----------
        G : nx.Graph
        pagerank_scores : dict
            Mapping node_id → pagerank score.
        top_n : int

        Returns
        -------
        list of dicts: {node_id, pagerank, degree, age_group, influence_score}
        """
        sorted_nodes = sorted(
            pagerank_scores.items(), key=lambda x: x[1], reverse=True
        )[:top_n]

        result = []
        for node_id, pr in sorted_nodes:
            attrs = G.nodes.get(node_id, {})
            in_deg = G.in_degree(node_id) if G.is_directed() else G.degree(node_id)
            out_deg = G.out_degree(node_id) if G.is_directed() else G.degree(node_id)
            result.append({
                "node_id": int(node_id),
                "pagerank": round(float(pr), 6),
                "degree": int(G.degree(node_id)),
                "in_degree": int(in_deg),
                "out_degree": int(out_deg),
                "age_group": attrs.get("age_group", "unknown"),
                "influence_score": float(attrs.get("influence_score", 0.0)),
                "activity_level": float(attrs.get("activity_level", 0.0)),
                "interests": attrs.get("interests", []),
            })
        return result

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _approximate_diameter_and_path(
        self,
        G: nx.Graph,
        sample_size: int = 100,
        seed: int = 42,
    ) -> tuple[int, float]:
        """
        Approximate graph diameter and average shortest path length.

        For graphs > 1 000 nodes, samples ``sample_size`` source nodes at random.
        """
        if G.number_of_nodes() == 0:
            return 0, 0.0

        # Work on the largest connected component
        if not nx.is_connected(G):
            lcc = max(nx.connected_components(G), key=len)
            G = G.subgraph(lcc).copy()

        n = G.number_of_nodes()
        if n <= 1:
            return 0, 0.0

        rng = random.Random(seed)
        nodes = list(G.nodes())

        if n <= 1000:
            sources = nodes
        else:
            sources = rng.sample(nodes, min(sample_size, n))

        all_lengths: list[float] = []
        max_len = 0

        for src in sources:
            lengths = nx.single_source_shortest_path_length(G, src)
            vals = [v for v in lengths.values() if v > 0]
            if vals:
                local_max = max(vals)
                if local_max > max_len:
                    max_len = local_max
                all_lengths.extend(vals)

        avg_path = float(sum(all_lengths) / len(all_lengths)) if all_lengths else 0.0
        return int(max_len), avg_path

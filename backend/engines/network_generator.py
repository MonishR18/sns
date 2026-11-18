"""
network_generator.py — NetworkGenerator for ViralScope

Generates synthetic social network graphs (Barabási–Albert, Watts–Strogatz,
Erdős–Rényi, Stochastic Block Model) and assigns realistic demographic
node attributes.
"""

from __future__ import annotations

import math
import random
from typing import Any

import networkx as nx
import numpy as np

# ---------------------------------------------------------------------------
# Interest categories available across the platform
# ---------------------------------------------------------------------------
INTEREST_CATEGORIES: list[str] = [
    "cricket",
    "bollywood",
    "tech_gadgets",
    "gaming",
    "fitness",
    "cooking_food",
    "travel",
    "music",
    "anime",
    "politics_news",
    "finance_investing",
    "fashion_beauty",
    "education_career",
    "sustainability",
    "memes_humor",
]

# Age-group weighted interest affinities (which interests each group skews toward)
AGE_INTEREST_WEIGHTS: dict[str, list[float]] = {
    "18-24": [0.8, 0.7, 0.9, 0.95, 0.6, 0.5, 0.7, 0.9, 0.85, 0.4, 0.3, 0.7, 0.75, 0.5, 0.95],
    "25-34": [0.85, 0.75, 0.85, 0.65, 0.8, 0.75, 0.8, 0.75, 0.55, 0.65, 0.65, 0.65, 0.85, 0.6, 0.70],
    "35-44": [0.90, 0.80, 0.70, 0.40, 0.75, 0.85, 0.75, 0.65, 0.25, 0.80, 0.75, 0.55, 0.70, 0.60, 0.50],
    "45-54": [0.90, 0.80, 0.55, 0.25, 0.65, 0.85, 0.65, 0.65, 0.15, 0.85, 0.80, 0.45, 0.55, 0.55, 0.35],
    "55-64": [0.85, 0.75, 0.40, 0.15, 0.55, 0.85, 0.60, 0.65, 0.10, 0.90, 0.75, 0.35, 0.45, 0.50, 0.25],
    "65+":   [0.80, 0.70, 0.30, 0.08, 0.45, 0.80, 0.55, 0.60, 0.05, 0.85, 0.65, 0.25, 0.35, 0.40, 0.15],
}


def _convert(obj: Any) -> Any:
    """Recursively convert numpy scalars to Python native types."""
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, dict):
        return {k: _convert(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_convert(v) for v in obj]
    return obj


class NetworkGenerator:
    """Generates synthetic social network graphs for ViralScope simulations."""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(
        self,
        profile: dict,
        n_nodes: int,
        seed: int,
        demographic_data: dict,
    ) -> nx.Graph:
        """
        Generate a graph according to the simulation profile.

        Parameters
        ----------
        profile : dict
            Simulation profile from ``simulation_profiles.json``.
        n_nodes : int
            Number of nodes in the graph.
        seed : int
            Random seed for reproducibility.
        demographic_data : dict
            Output of ``DemographicEngine.generate_distribution``.

        Returns
        -------
        nx.Graph
            Undirected graph with node attributes assigned.
        """
        graph_type: str = profile.get("graph_type", "barabasi_albert")
        params: dict = profile.get("params", {})

        if graph_type == "barabasi_albert":
            G = self._generate_barabasi_albert(n_nodes, params, seed)
        elif graph_type == "watts_strogatz":
            G = self._generate_watts_strogatz(n_nodes, params, seed)
        elif graph_type == "erdos_renyi":
            G = self._generate_erdos_renyi(n_nodes, params, seed)
        elif graph_type == "community":
            G = self._generate_community(n_nodes, params, seed)
        else:
            # Fallback: Barabási–Albert
            G = self._generate_barabasi_albert(n_nodes, {"m": 3}, seed)

        # Ensure the graph is undirected and connected (largest CC)
        if not isinstance(G, nx.Graph) or G.is_directed():
            G = G.to_undirected()
        if not nx.is_connected(G):
            lcc = max(nx.connected_components(G), key=len)
            G = G.subgraph(lcc).copy()
            # Re-label nodes to 0..N-1
            mapping = {old: new for new, old in enumerate(sorted(G.nodes()))}
            G = nx.relabel_nodes(G, mapping)

        self._assign_node_attributes(G, demographic_data, seed)
        return G

    def get_graph_data(self, G: nx.Graph) -> dict:
        """
        Serialise graph to a JSON-compatible dict.

        Returns
        -------
        dict with keys ``"nodes"`` (list of {id, ...attrs}) and
        ``"edges"`` (list of {source, target, weight}).
        """
        nodes = []
        for node_id, attrs in G.nodes(data=True):
            entry = {"id": int(node_id)}
            entry.update(_convert(attrs))
            nodes.append(entry)

        edges = []
        for u, v, data in G.edges(data=True):
            edges.append({
                "source": int(u),
                "target": int(v),
                "weight": float(data.get("weight", 1.0)),
            })

        return {"nodes": nodes, "edges": edges}

    # ------------------------------------------------------------------
    # Private graph builders
    # ------------------------------------------------------------------

    def _generate_barabasi_albert(
        self, n_nodes: int, params: dict, seed: int
    ) -> nx.Graph:
        m = int(params.get("m", 3))
        m = max(1, min(m, n_nodes - 1))
        G = nx.barabasi_albert_graph(n=n_nodes, m=m, seed=seed)
        # Add random edge weights
        py_rng = random.Random(seed)
        for u, v in G.edges():
            G[u][v]["weight"] = float(py_rng.uniform(0.1, 1.0))
        return G

    def _generate_watts_strogatz(
        self, n_nodes: int, params: dict, seed: int
    ) -> nx.Graph:
        k = int(params.get("k", 6))
        p = float(params.get("p", 0.1))
        k = max(2, min(k, n_nodes - 1))
        if k % 2 != 0:
            k += 1
        G = nx.watts_strogatz_graph(n=n_nodes, k=k, p=p, seed=seed)
        py_rng = random.Random(seed)
        for u, v in G.edges():
            G[u][v]["weight"] = float(py_rng.uniform(0.1, 1.0))
        return G

    def _generate_erdos_renyi(
        self, n_nodes: int, params: dict, seed: int
    ) -> nx.Graph:
        p = float(params.get("p", 0.02))
        G = nx.erdos_renyi_graph(n=n_nodes, p=p, seed=seed)
        py_rng = random.Random(seed)
        for u, v in G.edges():
            G[u][v]["weight"] = float(py_rng.uniform(0.1, 1.0))
        return G

    def _generate_community(
        self, n_nodes: int, params: dict, seed: int
    ) -> nx.Graph:
        """Build a Stochastic Block Model with community structure."""
        n_communities = int(params.get("communities", 8))
        intra_prob = float(params.get("intra_prob", 0.15))
        inter_prob = float(params.get("inter_prob", 0.01))

        # Distribute nodes across communities (roughly equal)
        sizes = []
        base_size = n_nodes // n_communities
        remainder = n_nodes % n_communities
        for i in range(n_communities):
            sizes.append(base_size + (1 if i < remainder else 0))

        # Build probability matrix
        p_matrix = []
        for i in range(n_communities):
            row = []
            for j in range(n_communities):
                if i == j:
                    row.append(intra_prob)
                else:
                    row.append(inter_prob)
            p_matrix.append(row)

        G = nx.stochastic_block_model(sizes, p_matrix, seed=seed)
        G = G.to_undirected()

        # Assign community membership as a node attribute
        node = 0
        for comm_id, size in enumerate(sizes):
            for _ in range(size):
                if node in G.nodes:
                    G.nodes[node]["community_id"] = comm_id
                node += 1

        py_rng = random.Random(seed)
        for u, v in G.edges():
            G[u][v]["weight"] = float(py_rng.uniform(0.1, 1.0))
        return G

    # ------------------------------------------------------------------
    # Node attribute assignment
    # ------------------------------------------------------------------

    def _assign_node_attributes(
        self,
        G: nx.Graph,
        demographic_data: dict,
        seed: int,
    ) -> None:
        """
        Assign realistic demographic and behavioural attributes to each node.

        Attributes assigned per node:
        - ``age_group``       — sampled from demographic distribution
        - ``interests``       — 2–5 interest categories weighted by age group
        - ``activity_level``  — float 0.1–1.0 (beta-distributed, moderate skew)
        - ``influence_score`` — derived from degree centrality (0.0–1.0)
        """
        py_rng = random.Random(seed)

        distribution: dict[str, int] = demographic_data.get("distribution", {})
        age_groups = list(distribution.keys())
        counts = list(distribution.values())
        total = sum(counts)
        weights = [c / total for c in counts]

        # Pre-compute degree centrality (influence proxy)
        degree_centrality = nx.degree_centrality(G)
        max_dc = max(degree_centrality.values()) if degree_centrality else 1.0
        if max_dc == 0:
            max_dc = 1.0

        for node_id in G.nodes():
            # Sample age group
            age_group = py_rng.choices(age_groups, weights=weights, k=1)[0]

            # Sample interests weighted by age group
            interest_weights_for_age = AGE_INTEREST_WEIGHTS.get(
                age_group, [1.0] * len(INTEREST_CATEGORIES)
            )
            n_interests = py_rng.randint(2, 5)
            # Weighted sampling without replacement
            chosen = set()
            probs = list(interest_weights_for_age)
            prob_sum = sum(probs)
            normalised = [p / prob_sum for p in probs]
            while len(chosen) < n_interests:
                idx = py_rng.choices(range(len(INTEREST_CATEGORIES)), weights=normalised, k=1)[0]
                chosen.add(INTEREST_CATEGORIES[idx])
            interests = list(chosen)

            # Activity level: beta distribution (alpha=2, beta=4) → skewed ~0.3
            raw_activity = float(py_rng.betavariate(2, 4))
            activity_level = round(0.1 + raw_activity * 0.9, 4)  # scale to [0.1, 1.0]

            # Influence score from degree centrality
            dc = degree_centrality.get(node_id, 0.0)
            influence_score = round(dc / max_dc, 4)

            G.nodes[node_id].update({
                "age_group": age_group,
                "interests": interests,
                "activity_level": activity_level,
                "influence_score": influence_score,
            })

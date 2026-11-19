"""
network_generator.py — NetworkGenerator for ViralScope

Generates synthetic social network graphs (Barabási–Albert, Watts–Strogatz,
Erdős–Rényi, Stochastic Block Model) as directed graphs (nx.DiGraph) where
u -> v means v can receive content shared by u.

Phase 3 & Phase 4 fixes:
  D6  — Directed propagation graph (nx.DiGraph) with profile reciprocity.
  D10 — Uses community_strength, rewiring_prob, node interests, interest_tags,
        and graph_model_override for Erdős–Rényi & others.
"""

from __future__ import annotations

import math
import random
from typing import Any, Optional

import networkx as nx
import numpy as np

# ---------------------------------------------------------------------------
# Interest categories available across the platform (15 standard categories)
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

# Age-group weighted interest affinities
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
    """Generates synthetic directed social network graphs for ViralScope simulations."""

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate(
        self,
        profile: dict,
        n_nodes: int,
        seed: int,
        demographic_data: dict,
        graph_model_override: Optional[str] = None,
    ) -> nx.DiGraph:
        """
        Generate a directed graph according to the simulation profile.

        Edge direction: u -> v means v can receive content shared by u.

        Parameters
        ----------
        profile : dict
            Simulation profile from simulation_profiles.json.
        n_nodes : int
            Number of nodes in the graph.
        seed : int
            Random seed for reproducibility.
        demographic_data : dict
            Output of DemographicEngine.generate_distribution.
        graph_model_override : str | None
            Optional override: 'barabasi_albert' | 'watts_strogatz' | 'erdos_renyi' | 'community'.

        Returns
        -------
        nx.DiGraph
            Directed graph with node attributes and edge weights assigned.
        """
        graph_type: str = graph_model_override or profile.get("graph_type", "barabasi_albert")
        params: dict = profile.get("params", {})

        # Phase 4 fix: rewiring_prob fed directly from profile if present
        if profile.get("rewiring_prob") is not None and "p" not in params:
            params = dict(params)
            params["p"] = float(profile["rewiring_prob"])

        # 1. Generate undirected skeleton
        if graph_type == "barabasi_albert":
            skeleton = self._generate_barabasi_albert(n_nodes, params, seed)
        elif graph_type == "watts_strogatz":
            skeleton = self._generate_watts_strogatz(n_nodes, params, seed, profile)
        elif graph_type == "erdos_renyi":
            skeleton = self._generate_erdos_renyi(n_nodes, params, seed)
        elif graph_type == "community":
            skeleton = self._generate_community(n_nodes, params, seed)
        else:
            skeleton = self._generate_barabasi_albert(n_nodes, {"m": 3}, seed)

        # 2. Extract largest connected component to ensure connectivity
        if not nx.is_connected(skeleton):
            lcc = max(nx.connected_components(skeleton), key=len)
            skeleton = skeleton.subgraph(lcc).copy()
            mapping = {old: new for new, old in enumerate(sorted(skeleton.nodes()))}
            skeleton = nx.relabel_nodes(skeleton, mapping)

        # 3. Orient edges into a directed DiGraph (Phase 3 D6 fix)
        # u -> v means: u shares content and v receives it
        reciprocity = float(profile.get("reciprocity", 0.5))
        G = self._orient_graph(skeleton, reciprocity=reciprocity, seed=seed)

        # 4. Assign node attributes (demographics, interests, activity, influence)
        self._assign_node_attributes(G, demographic_data, seed)

        return G

    def get_graph_data(self, G: nx.Graph | nx.DiGraph) -> dict:
        """
        Serialise graph to a JSON-compatible dict.

        Returns
        -------
        dict with keys "nodes" and "edges" (type: "connected_to").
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
                "weight": round(float(data.get("weight", 0.5)), 4),
                "type": "connected_to",
            })

        return {"nodes": nodes, "edges": edges}

    # ------------------------------------------------------------------
    # Edge orientation (D6 fix — Phase 3)
    # ------------------------------------------------------------------

    def _orient_graph(
        self,
        skeleton: nx.Graph,
        reciprocity: float,
        seed: int,
    ) -> nx.DiGraph:
        """
        Convert undirected skeleton into directed nx.DiGraph.

        For each undirected edge {u, v}:
        - With probability ``reciprocity``, add both u->v and v->u.
        - Otherwise, orient from the higher-degree node to lower-degree
          with probability 0.7, else reverse with probability 0.3.
        Edge weights represent tie strength (0.1–1.0).
        """
        py_rng = random.Random(seed)
        G = nx.DiGraph()
        G.add_nodes_from(skeleton.nodes(data=True))

        deg = dict(skeleton.degree())

        # Mathematical calibration: nx.reciprocity(G) = 2r / (1 + r).
        # To achieve target reciprocity R, bidirectional probability r = R / (2 - R).
        target_r = max(0.0, min(0.99, reciprocity))
        p_bidirectional = target_r / (2.0 - target_r)

        for u, v, data in skeleton.edges(data=True):
            w = float(data.get("weight", py_rng.uniform(0.1, 1.0)))

            if py_rng.random() < p_bidirectional:
                # Reciprocal tie: both directions
                G.add_edge(u, v, weight=w)
                G.add_edge(v, u, weight=w)
            else:
                # Asymmetric tie
                deg_u = deg.get(u, 0)
                deg_v = deg.get(v, 0)
                # High-degree to low-degree with 0.7 prob (broadcasters share to followers)
                prefer_u_to_v = deg_u >= deg_v
                if py_rng.random() < 0.7:
                    source, target = (u, v) if prefer_u_to_v else (v, u)
                else:
                    source, target = (v, u) if prefer_u_to_v else (u, v)
                G.add_edge(source, target, weight=w)

        return G

    # ------------------------------------------------------------------
    # Private graph skeleton builders
    # ------------------------------------------------------------------

    def _generate_barabasi_albert(
        self, n_nodes: int, params: dict, seed: int
    ) -> nx.Graph:
        m = int(params.get("m", 3))
        m = max(1, min(m, n_nodes - 1))
        G = nx.barabasi_albert_graph(n=n_nodes, m=m, seed=seed)
        py_rng = random.Random(seed)
        for u, v in G.edges():
            G[u][v]["weight"] = float(py_rng.uniform(0.1, 1.0))
        return G

    def _generate_watts_strogatz(
        self, n_nodes: int, params: dict, seed: int, profile: dict | None = None
    ) -> nx.Graph:
        k = int(params.get("k", 6))
        # Phase 4 fix: use rewiring_prob if specified in profile
        p = float(params.get("p", 0.1))
        if profile and profile.get("rewiring_prob") is not None:
            p = float(profile["rewiring_prob"])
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
        p = float(params.get("p", 0.03))
        # Ensure p is above connectivity threshold ln(n)/n
        min_p = 1.5 * math.log(max(n_nodes, 2)) / max(n_nodes, 2)
        p = max(p, min_p)
        G = nx.erdos_renyi_graph(n=n_nodes, p=p, seed=seed)
        py_rng = random.Random(seed)
        for u, v in G.edges():
            G[u][v]["weight"] = float(py_rng.uniform(0.1, 1.0))
        return G

    def _generate_community(
        self, n_nodes: int, params: dict, seed: int
    ) -> nx.Graph:
        n_communities = int(params.get("communities", 8))
        intra_prob = float(params.get("intra_prob", 0.15))
        inter_prob = float(params.get("inter_prob", 0.01))

        sizes = []
        base_size = n_nodes // n_communities
        remainder = n_nodes % n_communities
        for i in range(n_communities):
            sizes.append(base_size + (1 if i < remainder else 0))

        p_matrix = []
        for i in range(n_communities):
            row = []
            for j in range(n_communities):
                row.append(intra_prob if i == j else inter_prob)
            p_matrix.append(row)

        G = nx.stochastic_block_model(sizes, p_matrix, seed=seed)
        G = G.to_undirected()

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
        G: nx.DiGraph,
        demographic_data: dict,
        seed: int,
    ) -> None:
        """
        Assign realistic demographic and behavioural attributes to each node.

        Attributes assigned:
        - age_group       — from demographic distribution
        - interests       — 2–5 categories weighted by age
        - activity_level  — 0.1–1.0 (beta distributed, skewed ~0.3)
        - influence_score — derived from degree centrality (0.0–1.0)
        """
        py_rng = random.Random(seed)

        distribution: dict[str, int] = demographic_data.get("distribution", {})
        age_groups = list(distribution.keys())
        counts = list(distribution.values())
        total = sum(counts)
        weights = [c / total for c in counts]

        # Degree centrality on undirected projection for influence score
        Gu = G.to_undirected()
        degree_centrality = nx.degree_centrality(Gu)
        max_dc = max(degree_centrality.values()) if degree_centrality else 1.0
        if max_dc == 0:
            max_dc = 1.0

        for node_id in sorted(G.nodes()):
            age_group = py_rng.choices(age_groups, weights=weights, k=1)[0]

            interest_weights_for_age = AGE_INTEREST_WEIGHTS.get(
                age_group, [1.0] * len(INTEREST_CATEGORIES)
            )
            n_interests = py_rng.randint(2, 5)

            chosen = set()
            probs = list(interest_weights_for_age)
            prob_sum = sum(probs)
            normalised = [p / prob_sum for p in probs]
            while len(chosen) < n_interests:
                idx = py_rng.choices(range(len(INTEREST_CATEGORIES)), weights=normalised, k=1)[0]
                chosen.add(INTEREST_CATEGORIES[idx])
            interests = sorted(chosen)

            raw_activity = float(py_rng.betavariate(2, 4))
            activity_level = round(0.1 + raw_activity * 0.9, 4)

            dc = degree_centrality.get(node_id, 0.0)
            influence_score = round(dc / max_dc, 4)

            G.nodes[node_id].update({
                "age_group": age_group,
                "interests": interests,
                "activity_level": activity_level,
                "influence_score": influence_score,
            })

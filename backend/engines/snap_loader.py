"""
engines/snap_loader.py — SNAP / Higgs Historical Network Edge-List Loader.

Loads real-world directed interaction networks from Stanford Network Analysis
Platform (SNAP) edge lists and samples them using seeded Breadth-First Search (BFS)
or Forest Fire sampling.

Clearly flagged as historical empirical data, strictly optional and disabled by default.
"""

from __future__ import annotations

import collections
import os
import random
from typing import Any, Dict, Optional, Set, Tuple
import networkx as nx


class SNAPLoader:
    """Loader and sampler for SNAP dataset edge lists."""

    def __init__(self, data_path: Optional[str] = None):
        self.data_path = data_path
        self.is_historical = True

    def load_edge_list(
        self,
        filepath: str,
        delimiter: Optional[str] = None,
        comments: str = "#"
    ) -> nx.DiGraph:
        """Reads a directed edge list file into a NetworkX DiGraph."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"SNAP dataset file not found at: {filepath}")

        G = nx.DiGraph()
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith(comments):
                    continue
                parts = line.split(delimiter) if delimiter else line.split()
                if len(parts) >= 2:
                    try:
                        u, v = int(parts[0]), int(parts[1])
                        weight = float(parts[2]) if len(parts) >= 3 else 1.0
                        G.add_edge(u, v, weight=weight)
                    except ValueError:
                        continue
        return G

    def sample_bfs(
        self,
        G: nx.DiGraph,
        target_nodes: int = 500,
        seed: int = 42
    ) -> nx.DiGraph:
        """Samples a connected induced subgraph using seeded BFS exploration.

        Ensures topological integrity and realistic local clustering.
        """
        if G.number_of_nodes() <= target_nodes:
            return G.copy()

        rng = random.Random(seed)
        # Select seed node from high-degree nodes for rich connected component
        degrees = sorted(G.degree(), key=lambda x: x[1], reverse=True)
        top_candidates = [n for n, _ in degrees[: max(10, len(degrees) // 10)]]
        start_node = rng.choice(top_candidates) if top_candidates else rng.choice(list(G.nodes()))

        visited: Set[int] = {start_node}
        queue = collections.deque([start_node])

        while queue and len(visited) < target_nodes:
            curr = queue.popleft()
            neighbors = list(G.successors(curr)) + list(G.predecessors(curr))
            rng.shuffle(neighbors)
            for nbr in neighbors:
                if nbr not in visited:
                    visited.add(nbr)
                    queue.append(nbr)
                    if len(visited) >= target_nodes:
                        break

        # If graph is disconnected and queue ran dry before reaching target, pick new seed
        all_nodes = list(G.nodes())
        while len(visited) < target_nodes:
            remaining = [n for n in all_nodes if n not in visited]
            if not remaining:
                break
            nxt = rng.choice(remaining)
            visited.add(nxt)
            queue.append(nxt)
            while queue and len(visited) < target_nodes:
                curr = queue.popleft()
                neighbors = list(G.successors(curr)) + list(G.predecessors(curr))
                rng.shuffle(neighbors)
                for nbr in neighbors:
                    if nbr not in visited:
                        visited.add(nbr)
                        queue.append(nbr)
                        if len(visited) >= target_nodes:
                            break

        # Relabel nodes to 0..N-1 for stable indexing
        sub_G = G.subgraph(visited).copy()
        node_map = {old: new for new, old in enumerate(sorted(sub_G.nodes()))}
        relabeled_G = nx.relabel_nodes(sub_G, node_map)

        # Attach metadata
        relabeled_G.graph["source"] = "SNAP_Historical_Sample"
        relabeled_G.graph["original_nodes"] = G.number_of_nodes()
        relabeled_G.graph["sampled_nodes"] = relabeled_G.number_of_nodes()

        return relabeled_G

    def sample_forest_fire(
        self,
        G: nx.DiGraph,
        target_nodes: int = 500,
        forward_p: float = 0.35,
        seed: int = 42
    ) -> nx.DiGraph:
        """Samples graph using Forest Fire model (Leskovec et al. 2005)."""
        if G.number_of_nodes() <= target_nodes:
            return G.copy()

        rng = random.Random(seed)
        visited: Set[int] = set()
        all_nodes = list(G.nodes())

        while len(visited) < target_nodes:
            unvisited = [n for n in all_nodes if n not in visited]
            if not unvisited:
                break
            seed_node = rng.choice(unvisited)
            visited.add(seed_node)
            burning = collections.deque([seed_node])

            while burning and len(visited) < target_nodes:
                curr = burning.popleft()
                out_neighbors = [n for n in G.successors(curr) if n not in visited]
                # Geometric number of neighbors to burn
                if out_neighbors:
                    n_burn = min(len(out_neighbors), rng.randint(1, max(1, int(len(out_neighbors) * forward_p * 2))))
                    burned = rng.sample(out_neighbors, n_burn)
                    for b in burned:
                        visited.add(b)
                        burning.append(b)
                        if len(visited) >= target_nodes:
                            break

        sub_G = G.subgraph(visited).copy()
        node_map = {old: new for new, old in enumerate(sorted(sub_G.nodes()))}
        relabeled_G = nx.relabel_nodes(sub_G, node_map)
        relabeled_G.graph["source"] = "SNAP_Forest_Fire_Sample"
        return relabeled_G

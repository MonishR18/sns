"""
diffusion_engine.py — DiffusionEngine for ViralScope

Implements Independent Cascade (IC) and Linear Threshold (LT) diffusion
models with demographic-aware seed selection and propagation probability
computation. Also supports running multiple simulation trials.
"""

from __future__ import annotations

import random
from typing import Any

import networkx as nx
import numpy as np

from engines.demographic_engine import DemographicEngine

_demo_engine = DemographicEngine()


class DiffusionEngine:
    """
    Runs IC and LT diffusion simulations on NetworkX graphs.
    """

    # ------------------------------------------------------------------
    # Independent Cascade
    # ------------------------------------------------------------------

    def run_independent_cascade(
        self,
        G: nx.Graph,
        seed_nodes: list[int],
        propagation_probs: dict[tuple, float],
        max_rounds: int = 20,
        seed: int = 42,
    ) -> dict:
        """
        Run the Independent Cascade (IC) diffusion model.

        Each newly activated node gets ONE attempt per inactive neighbour with
        edge-specific probability. Stops when no new activations occur or
        ``max_rounds`` is reached.

        Returns
        -------
        dict:
            activated_nodes       — ordered list of activated node IDs
            propagation_history   — [{round, newly_activated: [node_ids]}]
            total_activated       — int
            n_rounds              — int
        """
        rng = random.Random(seed)

        activated: set[int] = set(seed_nodes)
        activation_round: dict[int, int] = {n: 0 for n in seed_nodes}
        newly_activated: list[int] = list(seed_nodes)
        history: list[dict] = [{
            "round": 0,
            "newly_activated": list(seed_nodes),
        }]

        for rnd in range(1, max_rounds + 1):
            if not newly_activated:
                break

            current_wave: list[int] = []
            for node in newly_activated:
                for neighbour in G.neighbors(node):
                    if neighbour in activated:
                        continue
                    edge_key = (min(node, neighbour), max(node, neighbour))
                    prob = propagation_probs.get(
                        edge_key,
                        propagation_probs.get((node, neighbour), 0.05),
                    )
                    if rng.random() < prob:
                        activated.add(neighbour)
                        activation_round[neighbour] = rnd
                        current_wave.append(neighbour)

            if current_wave:
                history.append({
                    "round": rnd,
                    "newly_activated": current_wave,
                })
            newly_activated = current_wave

        # Build ordered list (by activation round)
        activated_nodes = sorted(activation_round.keys(), key=lambda n: activation_round[n])

        return {
            "activated_nodes": activated_nodes,
            "activation_round": activation_round,
            "propagation_history": history,
            "total_activated": len(activated),
            "n_rounds": len(history) - 1,
        }

    # ------------------------------------------------------------------
    # Linear Threshold
    # ------------------------------------------------------------------

    def run_linear_threshold(
        self,
        G: nx.Graph,
        seed_nodes: list[int],
        thresholds: dict[int, float],
        influence_weights: dict[tuple, float],
        max_rounds: int = 20,
        seed: int = 42,
    ) -> dict:
        """
        Run the Linear Threshold (LT) diffusion model.

        A node activates when the cumulative influence from its activated
        neighbours exceeds its threshold.

        Returns
        -------
        dict: same structure as run_independent_cascade.
        """
        rng = random.Random(seed)  # noqa: F841 — kept for parity / future use

        activated: set[int] = set(seed_nodes)
        activation_round: dict[int, int] = {n: 0 for n in seed_nodes}
        newly_activated: list[int] = list(seed_nodes)
        history: list[dict] = [{
            "round": 0,
            "newly_activated": list(seed_nodes),
        }]

        for rnd in range(1, max_rounds + 1):
            if not newly_activated:
                break

            candidates: set[int] = set()
            for node in newly_activated:
                for neighbour in G.neighbors(node):
                    if neighbour not in activated:
                        candidates.add(neighbour)

            current_wave: list[int] = []
            for candidate in candidates:
                # Sum influence from activated neighbours
                total_influence = 0.0
                for neighbour in G.neighbors(candidate):
                    if neighbour in activated:
                        edge_key = (
                            min(candidate, neighbour),
                            max(candidate, neighbour),
                        )
                        w = influence_weights.get(
                            edge_key,
                            influence_weights.get((neighbour, candidate), 0.05),
                        )
                        total_influence += w

                threshold = thresholds.get(candidate, 0.3)
                if total_influence >= threshold:
                    activated.add(candidate)
                    activation_round[candidate] = rnd
                    current_wave.append(candidate)

            if current_wave:
                history.append({
                    "round": rnd,
                    "newly_activated": current_wave,
                })
            newly_activated = current_wave

        activated_nodes = sorted(activation_round.keys(), key=lambda n: activation_round[n])
        return {
            "activated_nodes": activated_nodes,
            "activation_round": activation_round,
            "propagation_history": history,
            "total_activated": len(activated),
            "n_rounds": len(history) - 1,
        }

    # ------------------------------------------------------------------
    # Seed selection
    # ------------------------------------------------------------------

    def compute_seed_nodes(
        self,
        G: nx.Graph,
        content: dict,
        node_data: dict[int, dict],
        n_seeds: int,
        seed: int,
    ) -> list[int]:
        """
        Select initial seed nodes weighted by content affinity × activity × influence.

        Parameters
        ----------
        G : nx.Graph
        content : dict
            Content scenario dict (must contain ``age_affinity`` and ``appeal_factor``).
        node_data : dict
            Mapping node_id → attribute dict.
        n_seeds : int
            Number of seed nodes to select.
        seed : int

        Returns
        -------
        list of node IDs
        """
        rng = random.Random(seed)

        nodes = list(G.nodes())
        scores: list[float] = []

        appeal = float(content.get("appeal_factor", 0.5))
        for nid in nodes:
            attrs = node_data.get(nid, {})
            age_group = attrs.get("age_group", "25-34")
            affinity = _demo_engine.age_content_affinity(content, age_group)
            activity = float(attrs.get("activity_level", 0.5))
            influence = float(attrs.get("influence_score", 0.5))
            score = affinity * activity * influence * appeal
            scores.append(max(score, 1e-6))

        # Weighted sampling without replacement
        total = sum(scores)
        probs = [s / total for s in scores]

        py_rng = random.Random(seed)
        chosen_indices = set()
        while len(chosen_indices) < min(n_seeds, len(nodes)):
            idx = py_rng.choices(range(len(nodes)), weights=probs, k=1)[0]
            chosen_indices.add(idx)
        return [nodes[i] for i in chosen_indices]

    # ------------------------------------------------------------------
    # Propagation probability computation
    # ------------------------------------------------------------------

    def compute_propagation_probs(
        self,
        G: nx.Graph,
        content: dict,
        node_data: dict[int, dict],
        base_prob: float,
        seed: int,
    ) -> dict[tuple, float]:
        """
        Compute per-edge propagation probability dict.

        Factors: appeal_factor, source node activity_level, age-group affinity match.

        Returns
        -------
        dict mapping (u, v) → probability float
        """
        py_rng = random.Random(seed)
        appeal = float(content.get("appeal_factor", 0.5))
        probs: dict[tuple, float] = {}

        for u, v in G.edges():
            u_attrs = node_data.get(u, {})
            v_attrs = node_data.get(v, {})

            u_activity = float(u_attrs.get("activity_level", 0.5))
            u_age = u_attrs.get("age_group", "25-34")
            v_age = v_attrs.get("age_group", "25-34")

            u_affinity = _demo_engine.age_content_affinity(content, u_age)
            v_affinity = _demo_engine.age_content_affinity(content, v_age)

            # Combined affinity: geometric mean of source & target
            combined_affinity = (u_affinity * v_affinity) ** 0.5

            # Edge weight (social tie strength)
            edge_weight = float(G[u][v].get("weight", 0.5))

            # Small noise for variability
            noise = float(py_rng.uniform(-0.01, 0.01))

            prob = base_prob * appeal * u_activity * combined_affinity * edge_weight + noise
            prob = max(0.001, min(0.95, prob))

            edge_key = (min(u, v), max(u, v))
            probs[edge_key] = prob

        return probs

    # ------------------------------------------------------------------
    # Multiple simulation runs
    # ------------------------------------------------------------------

    def run_multiple_simulations(
        self,
        G: nx.Graph,
        content: dict,
        profile: dict,
        node_data: dict[int, dict],
        n_runs: int = 5,
        model: str = "IC",
        seed: int = 42,
    ) -> dict:
        """
        Run the chosen diffusion model ``n_runs`` times with different seeds.

        Returns
        -------
        dict:
            mean_activated, std_activated, min_activated, max_activated,
            all_runs (list of run result dicts), best_run (closest to mean)
        """
        base_prob = float(profile.get("base_propagation_prob", 0.08))
        n_seeds_default = max(1, int(G.number_of_nodes() * 0.01))

        all_runs: list[dict] = []
        activated_counts: list[int] = []

        for i in range(n_runs):
            run_seed = seed + i * 1000

            seed_nodes = self.compute_seed_nodes(
                G, content, node_data, n_seeds_default, run_seed
            )
            prop_probs = self.compute_propagation_probs(
                G, content, node_data, base_prob, run_seed
            )

            if model == "LT":
                threshold_range = profile.get("threshold_range", [0.2, 0.5])
                run_rng = random.Random(run_seed)
                thresholds = {
                    n: float(run_rng.uniform(threshold_range[0], threshold_range[1]))
                    for n in G.nodes()
                }
                result = self.run_linear_threshold(
                    G,
                    seed_nodes,
                    thresholds,
                    prop_probs,
                    max_rounds=20,
                    seed=run_seed,
                )
            else:  # IC (default)
                result = self.run_independent_cascade(
                    G,
                    seed_nodes,
                    prop_probs,
                    max_rounds=20,
                    seed=run_seed,
                )

            result["run_index"] = i
            result["seed_nodes"] = seed_nodes
            all_runs.append(result)
            activated_counts.append(result["total_activated"])

        mean_act = float(np.mean(activated_counts))
        std_act = float(np.std(activated_counts))
        min_act = int(np.min(activated_counts))
        max_act = int(np.max(activated_counts))

        # Best run = closest to mean
        best_idx = int(np.argmin([abs(c - mean_act) for c in activated_counts]))
        best_run = all_runs[best_idx]

        return {
            "mean_activated": round(mean_act, 2),
            "std_activated": round(std_act, 2),
            "min_activated": min_act,
            "max_activated": max_act,
            "all_runs": all_runs,
            "best_run": best_run,
        }

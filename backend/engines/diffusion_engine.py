"""
diffusion_engine.py — DiffusionEngine for ViralScope

Implements Independent Cascade (IC) and Linear Threshold (LT) diffusion
models with demographic-aware seed selection and propagation probability
computation. Also supports running multiple simulation trials.

Phase-1 fixes applied:
  D1 — Propagation probability formula normalised around 1.
  D2 — n_seeds request field now passed through; seed_strategy supported.
  D7 — LT weights properly normalised per in-neighbours; unused rng removed.
  D8 — Virality score computed for every run, mean/std/min/max returned.
"""

from __future__ import annotations

import json
import math
import os
import random
from typing import Any

import networkx as nx
import numpy as np

from engines.demographic_engine import DemographicEngine

_demo_engine = DemographicEngine()
_TAG_MAP_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "interest_tag_map.json")


def _load_tag_map() -> dict[str, str]:
    try:
        with open(_TAG_MAP_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


_TAG_MAP = _load_tag_map()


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

        Each newly activated node gets ONE attempt per inactive successor
        (uses G.successors if directed, G.neighbors if undirected) with
        edge-specific probability. Stops when no new activations occur or
        ``max_rounds`` is reached.

        Returns
        -------
        dict:
            activated_nodes       — ordered list of activated node IDs
            activation_round      — {node_id: round}
            activated_by          — {node_id: parent_node_id or None}
            propagation_history   — [{round, newly_activated: [node_ids]}]
            total_activated       — int
            n_rounds              — int
        """
        rng = random.Random(seed)

        activated: set[int] = set(seed_nodes)
        activation_round: dict[int, int] = {n: 0 for n in seed_nodes}
        activated_by: dict[int, int | None] = {n: None for n in seed_nodes}
        newly_activated: list[int] = list(seed_nodes)
        history: list[dict] = [{
            "round": 0,
            "newly_activated": list(seed_nodes),
        }]

        is_directed = G.is_directed()

        for rnd in range(1, max_rounds + 1):
            if not newly_activated:
                break

            current_wave: list[int] = []
            for node in newly_activated:
                # Use successors for directed graphs, neighbors for undirected
                neighbours = list(G.successors(node)) if is_directed else list(G.neighbors(node))
                for neighbour in neighbours:
                    if neighbour in activated:
                        continue
                    edge_key = (node, neighbour)
                    prob = propagation_probs.get(
                        edge_key,
                        propagation_probs.get((neighbour, node), 0.05),
                    )
                    if rng.random() < prob:
                        activated.add(neighbour)
                        activation_round[neighbour] = rnd
                        activated_by[neighbour] = node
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
            "activated_by": activated_by,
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
        neighbours (predecessors for directed, neighbors for undirected)
        exceeds its threshold.  Weights are pre-normalised so that the
        total incoming weight for each node sums to ≤ 1.

        Returns
        -------
        dict: same structure as run_independent_cascade.
        """
        activated: set[int] = set(seed_nodes)
        activation_round: dict[int, int] = {n: 0 for n in seed_nodes}
        activated_by: dict[int, int | None] = {n: None for n in seed_nodes}
        newly_activated: list[int] = list(seed_nodes)
        history: list[dict] = [{
            "round": 0,
            "newly_activated": list(seed_nodes),
        }]

        is_directed = G.is_directed()

        for rnd in range(1, max_rounds + 1):
            if not newly_activated:
                break

            candidates: set[int] = set()
            for node in newly_activated:
                successors = list(G.successors(node)) if is_directed else list(G.neighbors(node))
                for neighbour in successors:
                    if neighbour not in activated:
                        candidates.add(neighbour)

            current_wave: list[int] = []
            dominant_parent: dict[int, int] = {}  # candidate → highest-weight activated neighbour

            for candidate in sorted(candidates):  # sorted for determinism
                # Sum influence from activated predecessors/neighbours
                predecessors = list(G.predecessors(candidate)) if is_directed else list(G.neighbors(candidate))
                total_influence = 0.0
                best_w = 0.0
                best_parent = None

                for neighbour in predecessors:
                    if neighbour in activated:
                        edge_key = (neighbour, candidate)
                        w = influence_weights.get(
                            edge_key,
                            influence_weights.get((candidate, neighbour), 0.0),
                        )
                        total_influence += w
                        if w > best_w:
                            best_w = w
                            best_parent = neighbour

                threshold = thresholds.get(candidate, 0.3)
                if total_influence >= threshold:
                    activated.add(candidate)
                    activation_round[candidate] = rnd
                    activated_by[candidate] = best_parent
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
            "activated_by": activated_by,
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
        strategy: str = "affinity",
        pagerank: dict | None = None,
    ) -> list[int]:
        """
        Select initial seed nodes.

        Parameters
        ----------
        G : nx.Graph
        content : dict
        node_data : dict
        n_seeds : int
        seed : int
        strategy : str
            ``"affinity"`` — weighted by content affinity × activity × influence.
            ``"pagerank"`` — top-N PageRank nodes.
            ``"random"``   — uniform random.

        Returns
        -------
        list of node IDs (exactly n_seeds, or all nodes if n_seeds ≥ N)
        """
        rng = random.Random(seed)
        nodes = list(G.nodes())
        n_seeds = min(n_seeds, len(nodes))

        if strategy == "pagerank" and pagerank:
            sorted_nodes = sorted(pagerank.items(), key=lambda x: x[1], reverse=True)
            return [int(n) for n, _ in sorted_nodes[:n_seeds]]

        if strategy == "random":
            return rng.sample(nodes, n_seeds)

        # Default: affinity-weighted sampling
        appeal = float(content.get("appeal_factor", 0.5))
        scores: list[float] = []
        for nid in nodes:
            attrs = node_data.get(nid, {})
            age_group = attrs.get("age_group", "25-34")
            affinity = _demo_engine.age_content_affinity(content, age_group)
            activity = float(attrs.get("activity_level", 0.5))
            influence = float(attrs.get("influence_score", 0.5))
            score = affinity * activity * influence * appeal
            scores.append(max(score, 1e-6))

        total = sum(scores)
        probs = [s / total for s in scores]

        chosen_indices: set[int] = set()
        while len(chosen_indices) < n_seeds:
            idx = rng.choices(range(len(nodes)), weights=probs, k=1)[0]
            chosen_indices.add(idx)
        return [nodes[i] for i in sorted(chosen_indices)]

    # ------------------------------------------------------------------
    # Propagation probability computation  (D1 fix)
    # ------------------------------------------------------------------

    def compute_propagation_probs(
        self,
        G: nx.Graph,
        content: dict,
        node_data: dict[int, dict],
        base_prob: float,
        seed: int,
        communities: list[list[int]] | None = None,
        community_strength: float = 0.5,
    ) -> dict[tuple, float]:
        """
        Compute per-edge propagation probability dict.

        Formula (D1 fix — factors normalised around 1):
            p_uv = clip(
                base_prob
                * appeal_gain             # 0.5 + 1.5 * appeal  → [0.5, 2.0]
                * affinity_term           # geomean(aff_src, aff_dst) / 0.5
                * activity_term           # activity_src / mean_activity
                * tie_term                # weight_uv / mean_weight
                * interest_term           # 1.0 (until Phase 4)
                * community_term          # 1.0 (until Phase 4)
                , 0.001, 0.95
            )

        No random noise — randomness belongs only in Bernoulli trials.

        Returns
        -------
        dict mapping (u, v) → probability float.
        For directed graphs u→v means content flows from u to v.
        """
        appeal = float(content.get("appeal_factor", 0.5))
        appeal_gain = 0.3 + 1.7 * appeal  # range [0.3, 2.0]

        # Compute mean activity level across all nodes
        activity_values = [
            float(node_data.get(n, {}).get("activity_level", 0.5))
            for n in G.nodes()
        ]
        mean_activity = sum(activity_values) / max(len(activity_values), 1)

        # Compute mean edge weight
        weights_all = [
            float(d.get("weight", 0.5))
            for _, _, d in G.edges(data=True)
        ]
        mean_weight = sum(weights_all) / max(len(weights_all), 1)

        # Build community membership map for community_term (Phase 4 stubs here)
        node_community: dict[int, int] = {}
        if communities:
            for cid, comm in enumerate(communities):
                for n in comm:
                    node_community[n] = cid

        # Pre-map content scenario interest tags to standard categories (Phase 4 fix)
        content_tags = content.get("interest_tags", [])
        mapped_content_interests: set[str] = set()
        for t in content_tags:
            mapped = _TAG_MAP.get(t, t)
            if mapped:
                mapped_content_interests.add(mapped)

        probs: dict[tuple, float] = {}

        is_directed = G.is_directed()
        edge_iter = G.edges(data=True) if is_directed else G.edges(data=True)

        for u, v, edge_data in edge_iter:
            u_attrs = node_data.get(u, {})
            v_attrs = node_data.get(v, {})

            u_activity = float(u_attrs.get("activity_level", 0.5))
            u_age = u_attrs.get("age_group", "25-34")
            v_age = v_attrs.get("age_group", "25-34")

            u_affinity = _demo_engine.age_content_affinity(content, u_age)
            v_affinity = _demo_engine.age_content_affinity(content, v_age)

            # Affinity term: geometric mean normalised to baseline of 0.5
            combined_affinity = (u_affinity * v_affinity) ** 0.5
            affinity_term = combined_affinity / 0.5  # normalised; ≈1.0 at baseline

            # Activity term
            activity_term = u_activity / max(mean_activity, 1e-6)

            # Tie-strength term
            edge_weight = float(edge_data.get("weight", 0.5))
            tie_term = edge_weight / max(mean_weight, 1e-6)

            # Interest term (Phase 4 fix)
            # Receiver's interest overlap with mapped scenario tags
            receiver_interests = set(v_attrs.get("interests", []))
            if mapped_content_interests and receiver_interests:
                overlap = len(receiver_interests & mapped_content_interests) / len(mapped_content_interests)
                interest_term = 0.6 + 0.8 * overlap
            else:
                interest_term = 1.0

            # Community term (Phase 4: intra vs inter community spread)
            if node_community:
                same_comm = node_community.get(u, -1) == node_community.get(v, -2)
                if same_comm:
                    community_term = 1.0
                else:
                    community_term = 1.0 - 0.6 * community_strength
            else:
                community_term = 1.0

            prob = (
                base_prob
                * appeal_gain
                * affinity_term
                * activity_term
                * tie_term
                * interest_term
                * community_term
            )
            prob = max(0.001, min(0.95, prob))

            edge_key = (u, v)
            probs[edge_key] = prob

        return probs

    def compute_lt_weights(
        self,
        G: nx.Graph,
        propagation_probs: dict[tuple, float],
    ) -> dict[tuple, float]:
        """
        Normalise propagation_probs so that each node's total incoming
        weight sums to ≤ 1 (D7 fix).

        Returns
        -------
        dict mapping (u, v) → normalised weight float.
        """
        # Compute in-weight sum per node
        in_weight_sum: dict[int, float] = {}
        is_directed = G.is_directed()

        for u, v in (G.edges() if not is_directed else G.edges()):
            w_uv = propagation_probs.get((u, v), 0.05)
            in_weight_sum[v] = in_weight_sum.get(v, 0.0) + w_uv
            if not is_directed:
                w_vu = propagation_probs.get((v, u), w_uv)
                in_weight_sum[u] = in_weight_sum.get(u, 0.0) + w_vu

        normalised: dict[tuple, float] = {}
        for u, v in (G.edges() if not is_directed else G.edges()):
            w_uv = propagation_probs.get((u, v), 0.05)
            denom = in_weight_sum.get(v, 1.0)
            normalised[(u, v)] = w_uv / max(denom, 1.0)  # cap at 1 per unit
            if not is_directed:
                w_vu = propagation_probs.get((v, u), w_uv)
                denom_u = in_weight_sum.get(u, 1.0)
                normalised[(v, u)] = w_vu / max(denom_u, 1.0)

        return normalised

    # ------------------------------------------------------------------
    # Auto-calibration  (Phase 1.2)
    # ------------------------------------------------------------------

    def calibrate_base_prob(
        self,
        G: nx.Graph,
        target_r0: float,
        content: dict,
        node_data: dict[int, dict],
        community_strength: float = 0.5,
    ) -> float:
        """
        Calibrate base_prob so that mean(p) × mean_excess_degree ≈ target_r0
        for a reference content item (appeal 0.5, average affinity).

        mean_excess_degree = (<k²> - <k>) / <k>  (Molloy-Reed criterion)
        """
        # Reference content: appeal 0.5, all affinities = 0.5
        ref_content = dict(content)
        ref_content["appeal_factor"] = 0.5
        # Build dummy affinity dict with all 0.5
        ref_content["age_affinity"] = {ag: 0.5 for ag in _demo_engine.AGE_GROUPS}

        # Use trial base_prob = 0.1 to get mean prob shape
        trial_probs = self.compute_propagation_probs(
            G, ref_content, node_data, base_prob=0.1, seed=42,
            community_strength=community_strength,
        )

        if not trial_probs:
            return 0.08

        mean_p_trial = sum(trial_probs.values()) / len(trial_probs)

        # Compute mean excess degree
        degrees = [d for _, d in G.degree()]
        mean_k = sum(degrees) / max(len(degrees), 1)
        mean_k2 = sum(d * d for d in degrees) / max(len(degrees), 1)
        excess_degree = (mean_k2 - mean_k) / max(mean_k, 1e-6)

        # target_r0 = calibrated_base_prob / trial_base_prob * mean_p_trial * excess_degree
        # calibrated_base_prob = target_r0 / (mean_p_trial / 0.1 * excess_degree)
        if mean_p_trial * excess_degree < 1e-9:
            return 0.08

        calibrated = target_r0 / ((mean_p_trial / 0.1) * excess_degree)
        calibrated = max(0.001, min(0.95, calibrated))
        return round(float(calibrated), 6)

    # ------------------------------------------------------------------
    # Multiple simulation runs  (D2, D8 fix)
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
        n_seeds: int = 5,
        seed_strategy: str = "affinity",
        base_prob_override: float | None = None,
        max_rounds: int = 20,
        communities: list[list[int]] | None = None,
        pagerank: dict | None = None,
    ) -> dict:
        """
        Run the chosen diffusion model ``n_runs`` times with different seeds.

        Parameters
        ----------
        n_seeds : int
            Exact number of seed nodes (D2 fix — no longer 1% of N).
        seed_strategy : str
            Seed selection strategy: "affinity" | "pagerank" | "random".
        base_prob_override : float | None
            Override profile's calibrated_base_prob.

        Returns
        -------
        dict:
            mean_activated, std_activated, min_activated, max_activated,
            all_runs (list of run result dicts), best_run (closest to mean),
            calibrated_base_prob
        """
        community_strength = float(profile.get("community_strength", 0.5))
        target_r0 = float(profile.get("target_r0", 1.0))

        # Auto-calibrate base_prob (Phase 1.2)
        calibrated_base_prob = self.calibrate_base_prob(
            G, target_r0, content, node_data, community_strength
        )
        base_prob = base_prob_override if base_prob_override is not None else calibrated_base_prob

        all_runs: list[dict] = []
        activated_counts: list[int] = []

        for i in range(n_runs):
            run_seed = seed + i * 1000

            seed_nodes = self.compute_seed_nodes(
                G, content, node_data, n_seeds, run_seed,
                strategy=seed_strategy, pagerank=pagerank,
            )
            prop_probs = self.compute_propagation_probs(
                G, content, node_data, base_prob, run_seed,
                communities=communities, community_strength=community_strength,
            )

            if model == "LT":
                threshold_range = profile.get("threshold_range", [0.2, 0.5])
                run_rng = random.Random(run_seed)
                thresholds = {
                    n: float(run_rng.uniform(threshold_range[0], threshold_range[1]))
                    for n in sorted(G.nodes())  # sorted for reproducibility
                }
                # Normalise weights for LT (D7 fix)
                lt_weights = self.compute_lt_weights(G, prop_probs)
                result = self.run_linear_threshold(
                    G,
                    seed_nodes,
                    thresholds,
                    lt_weights,
                    max_rounds=max_rounds,
                    seed=run_seed,
                )
            else:  # IC (default)
                result = self.run_independent_cascade(
                    G,
                    seed_nodes,
                    prop_probs,
                    max_rounds=max_rounds,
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

        # Best run = closest to mean (D8 — scoring will be done per-run in the router)
        best_idx = int(np.argmin([abs(c - mean_act) for c in activated_counts]))
        best_run = all_runs[best_idx]

        return {
            "mean_activated": round(mean_act, 2),
            "std_activated": round(std_act, 2),
            "min_activated": min_act,
            "max_activated": max_act,
            "all_runs": all_runs,
            "best_run": best_run,
            "calibrated_base_prob": calibrated_base_prob,
        }

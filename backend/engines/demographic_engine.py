"""
demographic_engine.py — DemographicEngine for ViralScope

Handles age-group distribution generation and demographic analysis
of propagation results for Indian social network simulations.
"""

from __future__ import annotations

import random
from typing import Any


class DemographicEngine:
    """Generates demographic distributions and computes age-group statistics."""

    AGE_GROUPS = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]

    # Approximate India internet-user weighted distribution
    INDIA_WEIGHTS: dict[str, float] = {
        "18-24": 0.20,
        "25-34": 0.22,
        "35-44": 0.18,
        "45-54": 0.14,
        "55-64": 0.14,
        "65+":   0.12,
    }

    def generate_distribution(
        self,
        mode: str,
        n_nodes: int,
        seed: int,
    ) -> dict[str, Any]:
        """
        Generate an age-group distribution for n_nodes users.

        Parameters
        ----------
        mode : str
            ``"balanced"`` — equal split across age groups.
            ``"india_weighted"`` — realistic Indian internet-user weights.
        n_nodes : int
            Total number of nodes in the network.
        seed : int
            Random seed for reproducibility.

        Returns
        -------
        dict with keys:
            ``"distribution"`` → {age_group: count}
            ``"weights"``      → {age_group: fraction}
        """
        rng = random.Random(seed)

        if mode == "balanced":
            weights = {ag: 1.0 / len(self.AGE_GROUPS) for ag in self.AGE_GROUPS}
        else:  # india_weighted (default)
            weights = dict(self.INDIA_WEIGHTS)

        # Normalise weights to ensure they sum to 1.0 exactly
        total_w = sum(weights.values())
        weights = {ag: w / total_w for ag, w in weights.items()}

        # Allocate counts; fix rounding so they sum to n_nodes
        distribution: dict[str, int] = {}
        allocated = 0
        age_group_list = self.AGE_GROUPS
        for i, ag in enumerate(age_group_list):
            if i == len(age_group_list) - 1:
                distribution[ag] = n_nodes - allocated
            else:
                cnt = round(weights[ag] * n_nodes)
                distribution[ag] = cnt
                allocated += cnt

        return {
            "distribution": distribution,
            "weights": {ag: round(w, 6) for ag, w in weights.items()},
        }

    def age_content_affinity(self, content: dict, age_group: str) -> float:
        """
        Return the content's age-group affinity score (0.0–1.0).

        Falls back to 0.5 if the age_group is not found.
        """
        age_affinity = content.get("age_affinity", {})
        return float(age_affinity.get(age_group, 0.5))

    def compute_age_group_stats(
        self,
        propagation_history: list[dict],
        node_data: dict[int, dict],
    ) -> dict[str, dict]:
        """
        Compute per-age-group reach statistics from a propagation result.

        Parameters
        ----------
        propagation_history : list of dicts
            Each dict: ``{"round": int, "newly_activated": [node_ids]}``
        node_data : dict
            Mapping node_id → attribute dict (must contain ``"age_group"``).

        Returns
        -------
        dict keyed by age_group:
            ``reached``              — number of activated nodes in this group
            ``total``                — total nodes in this group
            ``reach_rate``           — fraction reached (0.0–1.0)
            ``avg_activation_round`` — mean round at which nodes were activated
        """
        # Collect totals per age group
        group_totals: dict[str, int] = {ag: 0 for ag in self.AGE_GROUPS}
        for node_id, attrs in node_data.items():
            ag = attrs.get("age_group", "25-34")
            if ag in group_totals:
                group_totals[ag] += 1

        # Collect activated nodes with their round
        activated_round: dict[int, int] = {}
        for record in propagation_history:
            rnd = record.get("round", 0)
            for nid in record.get("newly_activated", []):
                activated_round[nid] = rnd

        # Aggregate per age group
        group_reached: dict[str, int] = {ag: 0 for ag in self.AGE_GROUPS}
        group_round_sum: dict[str, float] = {ag: 0.0 for ag in self.AGE_GROUPS}

        for node_id, rnd in activated_round.items():
            attrs = node_data.get(node_id, {})
            ag = attrs.get("age_group", "25-34")
            if ag in group_reached:
                group_reached[ag] += 1
                group_round_sum[ag] += rnd

        stats: dict[str, dict] = {}
        for ag in self.AGE_GROUPS:
            reached = group_reached[ag]
            total = group_totals[ag]
            reach_rate = reached / total if total > 0 else 0.0
            avg_round = (group_round_sum[ag] / reached) if reached > 0 else 0.0
            stats[ag] = {
                "reached": reached,
                "total": total,
                "reach_rate": round(reach_rate, 4),
                "avg_activation_round": round(avg_round, 2),
            }

        return stats

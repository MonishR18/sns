"""
demographic_engine.py — DemographicEngine for ViralScope

Handles age-group distribution generation, demographic analysis,
cross-age transmission matrices, and cohort-level reach metrics for
Indian social network simulations.

Phase 7 enhancements:
  - Loads cited demographic weights from data/india_age_weights.json.
  - Balanced mode produces cohorts equal to within ±1 node.
  - Computes mean_p_incoming, cascade_participation, and cross-age transmission matrix.
"""

from __future__ import annotations

import json
import os
import random
from typing import Any

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA_DIR = os.path.join(os.path.dirname(_HERE), "data")
_INDIA_WEIGHTS_PATH = os.path.join(_DATA_DIR, "india_age_weights.json")


def _load_india_weights() -> tuple[dict[str, float], dict]:
    """Load cited India age weights and metadata from JSON."""
    try:
        with open(_INDIA_WEIGHTS_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            shares = data.get("cohort_shares", {})
            return shares, data
    except Exception:
        fallback = {
            "18-24": 0.205,
            "25-34": 0.268,
            "35-44": 0.212,
            "45-54": 0.147,
            "55-64": 0.098,
            "65+":   0.070,
        }
        return fallback, {"status": "assumption", "source": "fallback"}


class DemographicEngine:
    """Generates demographic distributions and computes age-group statistics."""

    AGE_GROUPS = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]

    def __init__(self) -> None:
        self.INDIA_WEIGHTS, self.INDIA_METADATA = _load_india_weights()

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
            "balanced" — equal split across cohorts (all within ±1).
            "india_weighted" — cited Indian internet-user weights from Census/UN WPP.
        n_nodes : int
        seed : int

        Returns
        -------
        dict with keys: "distribution", "weights", "metadata"
        """
        if mode == "balanced":
            base_count = n_nodes // len(self.AGE_GROUPS)
            rem = n_nodes % len(self.AGE_GROUPS)
            distribution: dict[str, int] = {
                ag: base_count + (1 if i < rem else 0)
                for i, ag in enumerate(self.AGE_GROUPS)
            }
            weights = {ag: round(distribution[ag] / n_nodes, 6) for ag in self.AGE_GROUPS}
            metadata = {"source": "Hypothetical uniform distribution", "status": "balanced"}
        else:
            # india_weighted (cited published data)
            total_w = sum(self.INDIA_WEIGHTS.values())
            weights = {ag: w / total_w for ag, w in self.INDIA_WEIGHTS.items()}

            distribution = {}
            allocated = 0
            for i, ag in enumerate(self.AGE_GROUPS):
                if i == len(self.AGE_GROUPS) - 1:
                    distribution[ag] = n_nodes - allocated
                else:
                    cnt = round(weights[ag] * n_nodes)
                    distribution[ag] = cnt
                    allocated += cnt
            metadata = self.INDIA_METADATA

        return {
            "distribution": distribution,
            "weights": {ag: round(w, 6) for ag, w in weights.items()},
            "metadata": metadata,
        }

    def age_content_affinity(self, content: dict, age_group: str) -> float:
        """
        Return content's age-group affinity score (0.0–1.0).
        Ignores metadata keys like 'assumption'.
        """
        age_affinity = content.get("age_affinity", {})
        val = age_affinity.get(age_group, 0.5)
        try:
            return float(val)
        except (ValueError, TypeError):
            return 0.5

    def compute_age_group_stats(
        self,
        propagation_history: list[dict],
        node_data: dict[int, dict],
        best_run: dict | None = None,
        propagation_probs: dict[tuple, float] | None = None,
    ) -> dict[str, dict]:
        """
        Compute per-age-group reach statistics, mean incoming probability,
        and cascade participation share.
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

        # Aggregate reached counts and activation rounds
        group_reached: dict[str, int] = {ag: 0 for ag in self.AGE_GROUPS}
        group_round_sum: dict[str, float] = {ag: 0.0 for ag in self.AGE_GROUPS}

        for node_id, rnd in activated_round.items():
            attrs = node_data.get(node_id, {})
            ag = attrs.get("age_group", "25-34")
            if ag in group_reached:
                group_reached[ag] += 1
                group_round_sum[ag] += rnd

        # Cascade participation: fraction of sharing activations made by each cohort
        activated_by = best_run.get("activated_by", {}) if best_run else {}
        sharer_counts: dict[str, int] = {ag: 0 for ag in self.AGE_GROUPS}
        total_shares = 0
        for child_id, parent_id in activated_by.items():
            if parent_id is not None:
                parent_ag = node_data.get(parent_id, {}).get("age_group", "25-34")
                if parent_ag in sharer_counts:
                    sharer_counts[parent_ag] += 1
                    total_shares += 1

        # Mean incoming probability per cohort
        group_p_sum: dict[str, float] = {ag: 0.0 for ag in self.AGE_GROUPS}
        group_p_count: dict[str, int] = {ag: 0 for ag in self.AGE_GROUPS}
        if propagation_probs:
            for (u, v), p in propagation_probs.items():
                v_ag = node_data.get(v, {}).get("age_group", "25-34")
                if v_ag in group_p_sum:
                    group_p_sum[v_ag] += p
                    group_p_count[v_ag] += 1

        stats: dict[str, dict] = {}
        for ag in self.AGE_GROUPS:
            reached = group_reached[ag]
            total = group_totals[ag]
            reach_rate = reached / total if total > 0 else 0.0
            avg_round = (group_round_sum[ag] / reached) if reached > 0 else 0.0
            part = (sharer_counts[ag] / total_shares) if total_shares > 0 else (reached / max(sum(group_reached.values()), 1))
            mean_p = (group_p_sum[ag] / group_p_count[ag]) if group_p_count[ag] > 0 else None

            entry = {
                "reached": reached,
                "total": total,
                "reach_rate": round(reach_rate, 4),
                "avg_activation_round": round(avg_round, 2),
                "cascade_participation": round(part, 4),
            }
            if mean_p is not None:
                entry["mean_p_incoming"] = round(mean_p, 4)
            stats[ag] = entry

        return stats

    def compute_transmission_matrix(
        self,
        activated_by: dict[int, int | None],
        node_data: dict[int, dict],
    ) -> dict[str, dict[str, float]]:
        """
        Compute row-normalised cross-age transmission matrix:
        matrix[source_cohort][target_cohort] = fraction of source cohort's
        outgoing shares that reached target_cohort.

        Rows sum to 1.0 (or 1/6 uniform if a cohort made zero shares).
        """
        raw_counts: dict[str, dict[str, int]] = {
            src: {dst: 0 for dst in self.AGE_GROUPS}
            for src in self.AGE_GROUPS
        }

        for child_id, parent_id in activated_by.items():
            if parent_id is not None:
                src_ag = node_data.get(parent_id, {}).get("age_group", "25-34")
                dst_ag = node_data.get(child_id, {}).get("age_group", "25-34")
                if src_ag in raw_counts and dst_ag in raw_counts[src_ag]:
                    raw_counts[src_ag][dst_ag] += 1

        normalised: dict[str, dict[str, float]] = {}
        uniform_val = round(1.0 / len(self.AGE_GROUPS), 4)

        for src in self.AGE_GROUPS:
            row_sum = sum(raw_counts[src].values())
            if row_sum > 0:
                normalised[src] = {
                    dst: round(raw_counts[src][dst] / row_sum, 4)
                    for dst in self.AGE_GROUPS
                }
                # Fix floating point precision on last item so row sums to 1.0
                diff = 1.0 - sum(normalised[src].values())
                normalised[src][self.AGE_GROUPS[-1]] = round(
                    normalised[src][self.AGE_GROUPS[-1]] + diff, 4
                )
            else:
                normalised[src] = {dst: uniform_val for dst in self.AGE_GROUPS}

        return normalised

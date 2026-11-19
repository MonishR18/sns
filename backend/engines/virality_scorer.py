"""
virality_scorer.py — ViralityScorer for ViralScope

Computes a composite Virality Index (VI) from simulation results using
a weighted formula across four components: Reach, Velocity, Community Coverage,
and Cascade Depth.

Phase-1 fixes applied:
  D8 — Virality score computed for every run; mean/std/min/max/per_run_scores.
       Scoring config loaded from data/scoring_config.json.
       Velocity edge case fixed (no spread → velocity 0, not 0.048).
"""

from __future__ import annotations

import json
import os
from typing import Any


_DEFAULT_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "scoring_config.json"
)


def _load_scoring_config(path: str = _DEFAULT_CONFIG_PATH) -> dict:
    """Load scoring config JSON; fall back to defaults if unavailable."""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {
            "weights": {
                "reach": 0.45,
                "velocity": 0.20,
                "community_coverage": 0.20,
                "cascade_depth": 0.15,
            },
            "classification_thresholds": [
                {"min": 75.0, "label": "Very High"},
                {"min": 50.0, "label": "High"},
                {"min": 25.0, "label": "Medium"},
                {"min": 0.0,  "label": "Low"},
            ],
            "community_reach_threshold": 0.05,
            "max_rounds": 20,
            "note": "Defaults used (scoring_config.json not found).",
        }


class ViralityScorer:
    """Computes a 0–100 Virality Index from simulation and network data."""

    def __init__(self, config_path: str = _DEFAULT_CONFIG_PATH) -> None:
        self._cfg = _load_scoring_config(config_path)
        weights = self._cfg.get("weights", {})
        self.W_REACH = float(weights.get("reach", 0.45))
        self.W_VELOCITY = float(weights.get("velocity", 0.20))
        self.W_COMMUNITY = float(weights.get("community_coverage", 0.20))
        self.W_CASCADE = float(weights.get("cascade_depth", 0.15))
        self.COMMUNITY_REACH_THRESHOLD = float(
            self._cfg.get("community_reach_threshold", 0.05)
        )
        self.MAX_ROUNDS = int(self._cfg.get("max_rounds", 20))
        self.THRESHOLDS = [
            (float(t["min"]), t["label"])
            for t in self._cfg.get(
                "classification_thresholds",
                [
                    {"min": 75.0, "label": "Very High"},
                    {"min": 50.0, "label": "High"},
                    {"min": 25.0, "label": "Medium"},
                    {"min": 0.0,  "label": "Low"},
                ],
            )
        ]

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def compute_virality_score(
        self,
        simulation_result: dict,
        network_metrics: dict,
        content: dict,
        node_data: dict[int, dict],
    ) -> dict:
        """
        Compute the Virality Index for a single simulation run.

        Formula: VI = W_reach*R + W_vel*V + W_comm*C + W_casc*D (scaled 0–100)

        Parameters
        ----------
        simulation_result : dict
            Output of DiffusionEngine.run_independent_cascade / run_linear_threshold.
        network_metrics : dict
            Output of NetworkAnalyzer.compute_metrics.
        content : dict
        node_data : dict

        Returns
        -------
        dict:
            score, classification, components, explanation, scoring_config_note
        """
        n_nodes: int = network_metrics.get("n_nodes", 1)
        communities: list[list[int]] = network_metrics.get("communities", [])

        total_activated: int = simulation_result.get("total_activated", 0)
        activation_round: dict = simulation_result.get("activation_round", {})
        propagation_history: list[dict] = simulation_result.get("propagation_history", [])

        # -- R_norm: Normalised Reach ----------------------------------------
        r_norm = min(total_activated / max(n_nodes, 1), 1.0)

        # -- V_prop: Propagation Velocity (D8 fix) ----------------------------
        # If nothing spread beyond seeds, velocity is 0 (not the formula default)
        non_seed_rounds = [r for r in activation_round.values() if r > 0]
        if not non_seed_rounds:
            v_prop = 0.0
        else:
            avg_round = sum(non_seed_rounds) / len(non_seed_rounds)
            v_prop = 1.0 / (1.0 + avg_round)

        # -- C_cov: Community Coverage ----------------------------------------
        if communities:
            activated_set = set(activation_round.keys())
            reached_communities = 0
            for community in communities:
                comm_set = set(community)
                overlap = len(comm_set & activated_set)
                if len(comm_set) > 0 and overlap / len(comm_set) >= self.COMMUNITY_REACH_THRESHOLD:
                    reached_communities += 1
            c_cov = reached_communities / len(communities)
        else:
            c_cov = r_norm  # fallback: use reach as proxy

        # -- D_cascade: Cascade Depth ------------------------------------------
        actual_rounds = len(propagation_history) - 1  # subtract round-0 entry
        d_cascade = min(actual_rounds / self.MAX_ROUNDS, 1.0)

        # -- Composite VI (0–1 scale) ------------------------------------------
        vi_raw = (
            self.W_REACH * r_norm
            + self.W_VELOCITY * v_prop
            + self.W_COMMUNITY * c_cov
            + self.W_CASCADE * d_cascade
        )
        score = round(float(vi_raw * 100), 2)
        score = max(0.0, min(100.0, score))

        classification = self._classify(score)
        reached_comms_count = int(
            len([
                c for c in communities
                if set(c) & set(activation_round.keys()) and
                   len(set(c) & set(activation_round.keys())) / len(c) >= self.COMMUNITY_REACH_THRESHOLD
            ])
        ) if communities else 0

        avg_round_val = (sum(non_seed_rounds) / len(non_seed_rounds)) if non_seed_rounds else self.MAX_ROUNDS

        explanation = self._build_explanation(
            score, classification, r_norm, v_prop, c_cov, d_cascade,
            total_activated, n_nodes, len(communities),
            reached_comms_count,
            avg_round_val, actual_rounds,
        )

        return {
            "score": score,
            "classification": classification,
            "components": {
                "reach": round(r_norm, 4),
                "velocity": round(v_prop, 4),
                "community_coverage": round(c_cov, 4),
                "cascade_depth": round(d_cascade, 4),
            },
            "explanation": explanation,
            "scoring_config_note": self._cfg.get(
                "note",
                "Project-defined weights. Not industry standards.",
            ),
        }

    def compute_virality_across_runs(
        self,
        all_runs: list[dict],
        network_metrics: dict,
        content: dict,
        node_data: dict[int, dict],
    ) -> dict:
        """
        Compute Virality Index for every run, returning aggregate statistics.

        Returns
        -------
        dict with keys:
            score (mean), score_std, score_min, score_max,
            per_run_scores, per_component_means,
            classification, components (mean components),
            explanation, scoring_config_note
        """
        per_run_scores: list[float] = []
        per_run_components: list[dict] = []

        for run in all_runs:
            result = self.compute_virality_score(run, network_metrics, content, node_data)
            per_run_scores.append(result["score"])
            per_run_components.append(result["components"])

        if not per_run_scores:
            return self.compute_virality_score(
                {}, network_metrics, content, node_data
            )

        import statistics as _stats

        mean_score = round(sum(per_run_scores) / len(per_run_scores), 2)
        std_score = round(_stats.stdev(per_run_scores) if len(per_run_scores) > 1 else 0.0, 2)
        min_score = round(min(per_run_scores), 2)
        max_score = round(max(per_run_scores), 2)

        # Mean components
        component_keys = ["reach", "velocity", "community_coverage", "cascade_depth"]
        per_component_means = {
            k: round(sum(c[k] for c in per_run_components) / len(per_run_components), 4)
            for k in component_keys
        }

        classification = self._classify(mean_score)

        # Build explanation using mean-score result
        # Find run closest to mean for explanation detail
        closest_idx = min(range(len(per_run_scores)), key=lambda i: abs(per_run_scores[i] - mean_score))
        best_run_result = self.compute_virality_score(
            all_runs[closest_idx], network_metrics, content, node_data
        )

        return {
            "score": mean_score,
            "score_std": std_score,
            "score_min": min_score,
            "score_max": max_score,
            "per_run_scores": per_run_scores,
            "classification": classification,
            "components": per_component_means,
            "explanation": best_run_result["explanation"],
            "scoring_config_note": self._cfg.get(
                "note",
                "Project-defined weights. Not industry standards.",
            ),
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _classify(self, score: float) -> str:
        for threshold, label in self.THRESHOLDS:
            if score >= threshold:
                return label
        return "Low"

    def _build_explanation(
        self,
        score: float,
        classification: str,
        r_norm: float,
        v_prop: float,
        c_cov: float,
        d_cascade: float,
        total_activated: int,
        n_nodes: int,
        total_communities: int,
        reached_communities: int,
        avg_round: float,
        actual_rounds: int,
    ) -> str:
        reach_pct = round(r_norm * 100, 1)
        comm_pct = round(c_cov * 100, 1)

        lines = [
            f"Virality Index: {score:.1f}/100 — {classification}.",
            f"Content reached {total_activated:,} of {n_nodes:,} nodes ({reach_pct}% network reach).",
            f"Propagation spread across {reached_communities} of {total_communities} detected communities "
            f"({comm_pct}% community coverage).",
            f"Average activation occurred at round {avg_round:.1f} out of {self.MAX_ROUNDS} maximum rounds "
            f"(velocity score: {v_prop:.3f}).",
            f"Cascade ran for {actual_rounds} active rounds "
            f"(depth score: {d_cascade:.3f}).",
        ]

        if score >= 75:
            lines.append(
                "This content exhibits exceptional virality — it reached a large fraction of the network "
                "quickly and penetrated most communities."
            )
        elif score >= 50:
            lines.append(
                "This content shows strong virality — it spread widely and covered multiple communities, "
                "though some segments remained unreached."
            )
        elif score >= 25:
            lines.append(
                "This content achieved moderate virality — spread was meaningful but limited to certain "
                "communities or age groups."
            )
        else:
            lines.append(
                "This content showed low virality — it struggled to propagate beyond initial seed nodes "
                "or densely connected local clusters."
            )

        return " ".join(lines)

    @property
    def scoring_config(self) -> dict:
        """Return the full scoring config (for inclusion in API response)."""
        return dict(self._cfg)

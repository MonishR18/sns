"""
virality_scorer.py — ViralityScorer for ViralScope

Computes a composite Virality Index (VI) from simulation results using
a weighted formula across four components: Reach, Velocity, Community Coverage,
and Cascade Depth.
"""

from __future__ import annotations

from typing import Any


class ViralityScorer:
    """Computes a 0–100 Virality Index from simulation and network data."""

    # Weights for each sub-component (must sum to 1.0)
    W_REACH = 0.45       # R_norm — normalised reach
    W_VELOCITY = 0.20    # V_prop — propagation velocity
    W_COMMUNITY = 0.20   # C_cov  — community coverage
    W_CASCADE = 0.15     # D_cascade — cascade depth

    # Minimum fraction of a community's members that must be activated
    # for the community to be counted as "reached".
    COMMUNITY_REACH_THRESHOLD = 0.05

    # Maximum rounds (used to normalise D_cascade)
    MAX_ROUNDS = 20

    # Classification thresholds
    THRESHOLDS = [
        (75.0, "Very High"),
        (50.0, "High"),
        (25.0, "Medium"),
        (0.0,  "Low"),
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
        Compute the Virality Index for a simulation run.

        Formula: VI = 0.45*R_norm + 0.20*V_prop + 0.20*C_cov + 0.15*D_cascade

        Parameters
        ----------
        simulation_result : dict
            Output of DiffusionEngine.run_independent_cascade / run_linear_threshold
            (or best_run from run_multiple_simulations).
        network_metrics : dict
            Output of NetworkAnalyzer.compute_metrics.
        content : dict
            Content scenario dict.
        node_data : dict
            Mapping node_id → attribute dict.

        Returns
        -------
        dict:
            score          — float 0–100
            classification — str
            components     — {reach, velocity, community_coverage, cascade_depth}
            explanation    — str
        """
        n_nodes: int = network_metrics.get("n_nodes", 1)
        communities: list[list[int]] = network_metrics.get("communities", [])

        total_activated: int = simulation_result.get("total_activated", 0)
        activation_round: dict = simulation_result.get("activation_round", {})
        propagation_history: list[dict] = simulation_result.get("propagation_history", [])

        # -- R_norm: Normalised Reach ----------------------------------------
        r_norm = min(total_activated / max(n_nodes, 1), 1.0)

        # -- V_prop: Propagation Velocity --------------------------------------
        # Average activation round (excluding seed round 0)
        non_seed_rounds = [r for r in activation_round.values() if r > 0]
        if non_seed_rounds:
            avg_round = sum(non_seed_rounds) / len(non_seed_rounds)
        else:
            avg_round = self.MAX_ROUNDS  # worst case — nothing spread
        v_prop = 1.0 / (1.0 + avg_round)

        # -- C_cov: Community Coverage -----------------------------------------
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

        # -- Composite VI (0–1 scale) -------------------------------------------
        vi_raw = (
            self.W_REACH * r_norm
            + self.W_VELOCITY * v_prop
            + self.W_COMMUNITY * c_cov
            + self.W_CASCADE * d_cascade
        )
        # Scale 0–100
        score = round(float(vi_raw * 100), 2)
        score = max(0.0, min(100.0, score))

        classification = self._classify(score)
        explanation = self._build_explanation(
            score, classification, r_norm, v_prop, c_cov, d_cascade,
            total_activated, n_nodes, len(communities),
            int(len([c for c in communities if set(c) & set(activation_round.keys()) and
                     len(set(c) & set(activation_round.keys())) / len(c) >= self.COMMUNITY_REACH_THRESHOLD])),
            avg_round, actual_rounds,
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

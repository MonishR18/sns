"""
gemini_service.py — GeminiService for ViralScope

Generates AI-powered narrative insights about simulation results using
Google Gemini (model configurable via GEMINI_MODEL, default: gemini-1.5-flash).
Falls back cleanly to rich data-driven rule-based text when Gemini is
unavailable, no key is set, or response fails validation.

Phase 8 enhancements:
  D11 — Real community count used (no longer 0).
      — Compact payload support.
      — Numeric guard validating Gemini numbers against supplied ground truth.
      — Structured JSON / clean section extraction.
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Optional

logger = logging.getLogger("viralscope.gemini")


class GeminiService:
    """Wraps Google Generative AI to produce simulation narrative insights with numeric guards."""

    def __init__(self) -> None:
        api_key: Optional[str] = os.getenv("GEMINI_API_KEY")
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        self.available = False
        self.model: Any = None

        if api_key and api_key.strip() and api_key != "your_gemini_api_key_here":
            try:
                import google.generativeai as genai  # type: ignore
                genai.configure(api_key=api_key.strip())
                self.model = genai.GenerativeModel(self.model_name)
                self.available = True
            except Exception as e:
                logger.warning("Could not initialize Gemini: %s", e)
                self.available = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_simulation_insights(self, payload: dict) -> dict:
        """
        Generate narrative insights for a completed simulation run.

        Accepts either full simulation output or compact `summary_for_insights`.
        Validates output with a numeric guard; falls back to rule-based on any failure.
        """
        fallback = self._fallback_insights(payload)

        if not self.available:
            return fallback

        prompt = self._build_prompt(payload)
        try:
            response = self.model.generate_content(prompt)
            text = response.text or ""

            summary = self._extract_section(text, "SUMMARY") or fallback["summary"]
            prop = self._extract_section(text, "PROPAGATION") or fallback["propagation_analysis"]
            demo = self._extract_section(text, "DEMOGRAPHICS") or fallback["age_group_insights"]
            comm = self._extract_section(text, "COMMUNITIES") or fallback["community_insights"]
            concepts = self._extract_section(text, "CONCEPTS") or fallback["sna_concepts"]

            # Apply lightweight numeric guard
            summary = self._apply_numeric_guard(summary, payload, fallback["summary"])
            prop = self._apply_numeric_guard(prop, payload, fallback["propagation_analysis"])

            return {
                "summary": summary,
                "propagation_analysis": prop,
                "age_group_insights": demo,
                "community_insights": comm,
                "sna_concepts": concepts,
                "source": "gemini",
                "model": self.model_name,
            }
        except Exception as e:
            logger.warning("Gemini generation failed (%s), using rule-based fallback.", e)
            return fallback

    # ------------------------------------------------------------------
    # Prompt builder (compact & honest)
    # ------------------------------------------------------------------

    def _build_prompt(self, payload: dict) -> str:
        # Handles compact payload or full result
        content = payload.get("content", {})
        metrics = payload.get("network_metrics", {})
        virality = payload.get("virality_result", {})
        demo_stats = payload.get("demographic_stats") or payload.get("demographic_comparison") or {}
        sim_summary = payload.get("simulation_summary", {})

        topic = content.get("topic", "Content Scenario")
        category = content.get("category", "General")
        appeal = float(content.get("appeal_factor", 0.5))

        vi_score = float(virality.get("score", 0.0))
        vi_class = virality.get("classification", "Low")
        components = virality.get("components", {})

        n_nodes = int(metrics.get("n_nodes", 500))
        n_edges = int(metrics.get("n_edges", 0))
        avg_degree = float(metrics.get("avg_degree", 0.0))
        modularity = float(metrics.get("modularity", 0.0))

        # Real community count (D11 fix: read n_communities integer)
        n_communities = int(
            metrics.get("n_communities", len(metrics.get("communities", [])))
        )
        avg_cluster = float(metrics.get("avg_clustering", 0.0))

        mean_activated = float(sim_summary.get("mean_activated", 0.0))
        model_used = sim_summary.get("model", "IC")
        n_runs = int(sim_summary.get("n_runs", 5))

        demo_lines = []
        for ag, stats in demo_stats.items():
            rr = round(float(stats.get("reach_rate", 0)) * 100, 1)
            demo_lines.append(f"  - {ag}: {rr}% reach rate")
        demo_text = "\n".join(demo_lines) if demo_lines else "  No demographic data."

        return f"""You are a specialized social network analyst explaining information diffusion simulation results.
DISCLOSURE NOTICE: All simulated users are synthetic. Demographic preferences are simulation assumptions.
Platform profiles are illustrative models, not replicas of commercial algorithms. Do NOT claim real-world virality guarantees.
STRICT RULE: Use ONLY the exact numbers provided below. Do NOT recompute or invent any numbers.

## Simulation Data
- Scenario: {topic} (Category: {category}, Appeal: {appeal:.2f})
- Platform Model: {model_used} | Monte Carlo Trials: {n_runs}
- Network Scale: {n_nodes:,} synthetic nodes, {n_edges:,} edges, Avg Degree: {avg_degree:.2f}
- Communities Detected: {n_communities} | Modularity: {modularity:.3f} | Avg Clustering: {avg_cluster:.4f}
- Virality Index (VI): {vi_score:.1f}/100 — {vi_class}
- Mean Reach: {mean_activated:.1f} of {n_nodes:,} nodes ({mean_activated/max(n_nodes,1)*100:.1f}%)
- Components: Reach={components.get('reach', 0):.3f}, Velocity={components.get('velocity', 0):.3f}, CommunityCov={components.get('community_coverage', 0):.3f}, Depth={components.get('cascade_depth', 0):.3f}
- Cohort Reach:
{demo_text}

Provide concise analysis using these EXACT headers:

[SUMMARY]
2 sentences on overall performance referencing the Virality Index of {vi_score:.1f}/100 ({vi_class}) and expected reach.

[PROPAGATION]
Explain how content diffused through {model_used}. Discuss cascade depth and velocity using provided metrics.

[DEMOGRAPHICS]
Compare cohort receptivity based on Indian demographics and content type. Note these are simulation assumptions.

[COMMUNITIES]
Discuss cross-community spread across the {n_communities} detected communities and modularity ({modularity:.3f}).

[CONCEPTS]
Briefly explain 2 core SNA concepts shown here (e.g. hubs, weak ties, threshold effects).
"""

    # ------------------------------------------------------------------
    # Numeric Guard (Phase 8 requirement)
    # ------------------------------------------------------------------

    def _apply_numeric_guard(self, text: str, payload: dict, fallback_text: str) -> str:
        """
        Lightweight numeric guard: checks numbers in the generated text.
        If a number is found that diverges wildly from known ground-truth,
        falls back to deterministic text to prevent hallucinated statistics.
        """
        virality = payload.get("virality_result", {})
        score = float(virality.get("score", 0.0))

        # Check if the score is mentioned; if mentioned, ensure within 5% of actual
        score_matches = re.findall(r"(\d+(?:\.\d+)?)\s*(?:/100|points|score)", text, re.IGNORECASE)
        for m in score_matches:
            val = float(m)
            if abs(val - score) > 5.0 and val > 10:  # clear hallucination
                logger.warning("Numeric guard triggered: text claims score %s, actual is %s", val, score)
                return fallback_text

        return text

    # ------------------------------------------------------------------
    # Rule-based fallback insights (deterministic, data-driven)
    # ------------------------------------------------------------------

    def _fallback_insights(self, payload: dict) -> dict:
        content = payload.get("content", {})
        metrics = payload.get("network_metrics", {})
        virality = payload.get("virality_result", {})
        demo_stats = payload.get("demographic_stats") or payload.get("demographic_comparison") or {}
        sim_summary = payload.get("simulation_summary", {})

        topic = content.get("topic", "this content scenario")
        category = content.get("category", "content")
        vi_score = float(virality.get("score", 0.0))
        vi_class = virality.get("classification", "Low")
        components = virality.get("components", {})
        reach_pct = round(float(components.get("reach", 0.0)) * 100, 1)
        velocity = float(components.get("velocity", 0.0))
        comm_cov = round(float(components.get("community_coverage", 0.0)) * 100, 1)
        cascade = round(float(components.get("cascade_depth", 0.0)), 3)

        n_nodes = int(metrics.get("n_nodes", 500))
        n_communities = int(
            metrics.get("n_communities", len(metrics.get("communities", [])))
        )
        modularity = float(metrics.get("modularity", 0.0))
        avg_degree = float(metrics.get("avg_degree", 0.0))
        avg_cluster = float(metrics.get("avg_clustering", 0.0))

        mean_activated = float(sim_summary.get("mean_activated", 0.0))
        model_used = sim_summary.get("model", "IC")

        best_group, worst_group = "25-34", "65+"
        best_rate, worst_rate = 0.0, 1.0
        for ag, stats in demo_stats.items():
            rr = float(stats.get("reach_rate", 0.0))
            if rr > best_rate:
                best_rate, best_group = rr, ag
            if rr < worst_rate:
                worst_rate, worst_group = rr, ag

        summary = (
            f"The simulation of '{topic}' ({category}) produced a Virality Index of "
            f"{vi_score:.1f}/100, classified as {vi_class}. "
            f"Across {n_nodes:,} simulated users, an average of {mean_activated:.1f} nodes "
            f"({reach_pct}% network reach) were activated across simulation trials."
        )

        model_name = "Independent Cascade (probabilistic relay)" if model_used == "IC" else "Linear Threshold (social reinforcement)"
        propagation_analysis = (
            f"Under the {model_name} model, the cascade achieved a velocity score of {velocity:.3f} "
            f"and depth score of {cascade:.3f}. Community coverage reached {comm_cov}%, "
            f"with an average node degree of {avg_degree:.2f} driving transmission pathways."
        )

        age_group_insights = (
            f"The highest adoption occurred in the {best_group} cohort ({round(best_rate * 100, 1)}% reach), "
            f"while the {worst_group} cohort reached {round(worst_rate * 100, 1)}%. "
            f"Note: Age affinities are simulation assumptions reflecting typical Indian digital consumption patterns."
        )

        community_insights = (
            f"The network revealed {n_communities} detected communities with a modularity of {modularity:.3f} "
            f"and clustering coefficient of {avg_cluster:.4f}. Content penetrated {comm_cov}% of detected groups."
        )

        sna_concepts = (
            "**Super-Spreaders & Hubs:** High-degree nodes disproportionately accelerate information cascade velocity.\n\n"
            "**Modularity & Echo Chambers:** Higher modularity impedes cross-community diffusion without bridging nodes.\n\n"
            "**Complex Contagion (LT):** Linear threshold dynamics require multiple exposures, creating local tipping points."
        )

        return {
            "summary": summary,
            "propagation_analysis": propagation_analysis,
            "age_group_insights": age_group_insights,
            "community_insights": community_insights,
            "sna_concepts": sna_concepts,
            "source": "fallback",
            "model": "rule_based_engine",
        }

    # ------------------------------------------------------------------
    # Section extractor
    # ------------------------------------------------------------------

    def _extract_section(self, text: str, section: str) -> str:
        pattern = rf"\[{section}\](.*?)(?=\[[A-Z]+\]|$)"
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        pattern2 = rf"\*\*\[{section}\]\*\*(.*?)(?=\*\*\[[A-Z]+\]\*\*|$)"
        match2 = re.search(pattern2, text, re.DOTALL | re.IGNORECASE)
        if match2:
            return match2.group(1).strip()
        return ""

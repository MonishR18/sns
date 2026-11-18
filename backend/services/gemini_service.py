"""
gemini_service.py — GeminiService for ViralScope

Generates AI-powered narrative insights about simulation results using
Google Gemini (gemini-1.5-flash). Falls back to rich rule-based text
when Gemini is unavailable or quota is exceeded.
"""

from __future__ import annotations

import os
import re
from typing import Any, Optional


class GeminiService:
    """Wraps Google Generative AI to produce simulation narrative insights."""

    def __init__(self) -> None:
        api_key: Optional[str] = os.getenv("GEMINI_API_KEY")
        self.available = False
        self.model: Any = None

        if api_key and api_key.strip() and api_key != "your_gemini_api_key_here":
            try:
                import google.generativeai as genai  # type: ignore
                genai.configure(api_key=api_key.strip())
                self.model = genai.GenerativeModel("gemini-1.5-flash")
                self.available = True
            except Exception:
                self.available = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def generate_simulation_insights(self, payload: dict) -> dict:
        """
        Generate narrative insights for a completed simulation run.

        Parameters
        ----------
        payload : dict
            Keys expected: content, network_metrics, virality_result,
            demographic_stats, simulation_summary.

        Returns
        -------
        dict:
            summary, propagation_analysis, age_group_insights,
            community_insights, sna_concepts, source
        """
        if not self.available:
            return self._fallback_insights(payload)

        prompt = self._build_prompt(payload)
        fallback = self._fallback_insights(payload)
        try:
            response = self.model.generate_content(prompt)
            text = response.text
            summary = self._extract_section(text, "SUMMARY") or fallback["summary"]
            prop = self._extract_section(text, "PROPAGATION") or fallback["propagation_analysis"]
            demo = self._extract_section(text, "DEMOGRAPHICS") or fallback["age_group_insights"]
            comm = self._extract_section(text, "COMMUNITIES") or fallback["community_insights"]
            concepts = self._extract_section(text, "CONCEPTS") or fallback["sna_concepts"]
            return {
                "summary": summary,
                "propagation_analysis": prop,
                "age_group_insights": demo,
                "community_insights": comm,
                "sna_concepts": concepts,
                "source": "gemini",
            }
        except Exception:
            return fallback

    # ------------------------------------------------------------------
    # Prompt builder
    # ------------------------------------------------------------------

    def _build_prompt(self, payload: dict) -> str:
        content = payload.get("content", {})
        metrics = payload.get("network_metrics", {})
        virality = payload.get("virality_result", {})
        demo_stats = payload.get("demographic_stats", {})
        sim_summary = payload.get("simulation_summary", {})

        topic = content.get("topic", "Unknown Topic")
        category = content.get("category", "Unknown")
        appeal = content.get("appeal_factor", 0.5)
        vi_score = virality.get("score", 0)
        vi_class = virality.get("classification", "Low")
        components = virality.get("components", {})

        n_nodes = metrics.get("n_nodes", 0)
        n_edges = metrics.get("n_edges", 0)
        avg_degree = metrics.get("avg_degree", 0)
        modularity = metrics.get("modularity", 0)
        n_communities = len(metrics.get("communities", []))
        avg_cluster = metrics.get("avg_clustering", 0)

        mean_activated = sim_summary.get("mean_activated", 0)
        model_used = sim_summary.get("model", "IC")
        n_runs = sim_summary.get("n_runs", 1)

        # Demographic summary
        demo_lines = []
        for ag, stats in demo_stats.items():
            rr = round(stats.get("reach_rate", 0) * 100, 1)
            demo_lines.append(f"  - {ag}: {stats.get('reached', 0)} reached ({rr}% reach rate)")
        demo_text = "\n".join(demo_lines) if demo_lines else "  No demographic data."

        prompt = f"""You are an expert social network analyst specialising in information diffusion on Indian social media platforms.
Analyse the following viral simulation results and provide structured insights.

## Simulation Context
- **Content Topic:** {topic}
- **Category:** {category}
- **Appeal Factor:** {appeal:.2f} (0–1 scale)
- **Diffusion Model:** {model_used} ({'Independent Cascade' if model_used == 'IC' else 'Linear Threshold'})
- **Simulation Runs:** {n_runs}

## Network Structure
- Nodes: {n_nodes:,} | Edges: {n_edges:,}
- Avg Degree: {avg_degree:.2f} | Modularity: {modularity:.3f}
- Communities Detected: {n_communities}
- Avg Clustering Coefficient: {avg_cluster:.4f}

## Virality Results
- **Virality Index:** {vi_score:.1f}/100 — **{vi_class}**
- Mean Activated Nodes: {mean_activated:.0f} of {n_nodes:,}
- Reach Component: {components.get('reach', 0):.3f}
- Velocity Component: {components.get('velocity', 0):.3f}
- Community Coverage: {components.get('community_coverage', 0):.3f}
- Cascade Depth: {components.get('cascade_depth', 0):.3f}

## Demographic Breakdown
{demo_text}

---
Provide your analysis in the following sections (use the exact headers):

**[SUMMARY]**
Write 2–3 sentences summarising how this content performed overall, referencing the virality index and reach percentage.

**[PROPAGATION]**
Explain the propagation pattern. Discuss velocity, cascade depth, and what the {model_used} model tells us about how this content spread. Reference specific numbers.

**[DEMOGRAPHICS]**
Analyse which age groups were most and least receptive. Explain likely reasons based on the content category and Indian demographics.

**[COMMUNITIES]**
Discuss how the content spread across communities. Comment on the modularity ({modularity:.3f}) and whether the content bridged or stayed within communities.

**[CONCEPTS]**
Briefly explain 2–3 key SNA concepts demonstrated by this simulation (e.g., super-spreaders, echo chambers, threshold effects, network hubs). Keep it educational but accessible.
"""
        return prompt

    # ------------------------------------------------------------------
    # Rule-based fallback insights
    # ------------------------------------------------------------------

    def _fallback_insights(self, payload: dict) -> dict:
        """Generate meaningful, data-driven text insights without Gemini."""
        content = payload.get("content", {})
        metrics = payload.get("network_metrics", {})
        virality = payload.get("virality_result", {})
        demo_stats = payload.get("demographic_stats", {})
        sim_summary = payload.get("simulation_summary", {})

        topic = content.get("topic", "this content")
        category = content.get("category", "content")
        vi_score = virality.get("score", 0)
        vi_class = virality.get("classification", "Low")
        components = virality.get("components", {})
        reach = round(components.get("reach", 0) * 100, 1)
        velocity = components.get("velocity", 0)
        comm_cov = round(components.get("community_coverage", 0) * 100, 1)
        cascade = round(components.get("cascade_depth", 0), 3)

        n_nodes = metrics.get("n_nodes", 0)
        n_communities = len(metrics.get("communities", []))
        modularity = metrics.get("modularity", 0)
        avg_degree = metrics.get("avg_degree", 0)
        avg_cluster = metrics.get("avg_clustering", 0)

        mean_activated = sim_summary.get("mean_activated", 0)
        model_used = sim_summary.get("model", "IC")

        # Find best and worst demographic groups
        best_group, worst_group = "25-34", "65+"
        best_rate, worst_rate = 0.0, 1.0
        for ag, stats in demo_stats.items():
            rr = stats.get("reach_rate", 0)
            if rr > best_rate:
                best_rate, best_group = rr, ag
            if rr < worst_rate:
                worst_rate, worst_group = rr, ag

        # -- SUMMARY
        summary = (
            f"The simulation of '{topic}' (category: {category}) achieved a Virality Index of "
            f"{vi_score:.1f}/100, classified as **{vi_class}**. "
            f"Across {n_nodes:,} simulated users, an average of {mean_activated:.0f} nodes "
            f"({reach}% of the network) were activated. "
            f"{'This represents strong viral potential in the Indian digital ecosystem.' if vi_score >= 50 else 'The content showed limited spread, suggesting niche or barrier-limited appeal.'}"
        )

        # -- PROPAGATION
        model_name = "Independent Cascade" if model_used == "IC" else "Linear Threshold"
        velocity_desc = "rapid" if velocity > 0.25 else "moderate" if velocity > 0.12 else "slow"
        propagation_analysis = (
            f"Under the {model_name} model, content spread with {velocity_desc} velocity "
            f"(velocity score: {velocity:.3f}). "
            f"The cascade ran for {round(cascade * 20):.0f} active rounds out of a maximum of 20, "
            f"indicating {'deep and sustained' if cascade > 0.5 else 'short-lived'} propagation. "
            f"Community coverage reached {comm_cov}% — "
            f"{'suggesting the content crossed community boundaries effectively' if comm_cov > 60 else 'indicating the content largely stayed within certain communities'}. "
            f"The network's average degree of {avg_degree:.1f} {'facilitated' if avg_degree > 5 else 'limited'} rapid information relay."
        )

        # -- DEMOGRAPHICS
        age_group_insights = (
            f"The most receptive age group was **{best_group}** with a reach rate of "
            f"{round(best_rate * 100, 1)}%, which aligns with the typical consumer profile for "
            f"{category} content in India. "
            f"The least reached group was **{worst_group}** at {round(worst_rate * 100, 1)}% reach, "
            f"reflecting lower affinity or reduced platform activity in that demographic. "
            f"India's young internet user base (18–34) dominates active sharing behaviour, "
            f"making age-targeted content seeding a critical strategy."
        )

        # -- COMMUNITIES
        community_insights = (
            f"The network contains {n_communities} detected communities with a modularity score "
            f"of {modularity:.3f} ({'high' if modularity > 0.4 else 'moderate' if modularity > 0.2 else 'low'} community structure). "
            f"Content reached {comm_cov}% of these communities. "
            f"{'High modularity suggests strong echo chambers, meaning content that breaches inter-community bridges (structural holes) achieves disproportionate reach.' if modularity > 0.4 else 'Moderate modularity allowed for relatively fluid cross-community spread, reducing the impact of echo chamber effects.'} "
            f"The average clustering coefficient of {avg_cluster:.3f} indicates "
            f"{'tightly knit local clusters that can amplify content rapidly within communities.' if avg_cluster > 0.3 else 'loosely connected local groups, requiring hub nodes to bridge communities.'}"
        )

        # -- SNA CONCEPTS
        sna_concepts = (
            "**Super-spreaders (Hubs):** Nodes with disproportionately high degree (following a power-law "
            "in Barabási–Albert networks) act as super-spreaders, activating dozens of neighbours in a single round. "
            "Seeding these nodes first dramatically amplifies virality.\n\n"
            "**Echo Chambers & Modularity:** High modularity (>0.4) indicates communities are insular — "
            "content tends to circulate within a community rather than bridging to others. "
            "This is especially pronounced on WhatsApp/Telegram-style repost-centric networks.\n\n"
            "**Threshold Effects (LT Model):** In Linear Threshold models, nodes only activate when "
            "enough of their neighbours are already activated. This creates cascade 'tipping points' — "
            "content can lie dormant and then explode suddenly once a critical mass is reached in dense clusters."
        )

        return {
            "summary": summary,
            "propagation_analysis": propagation_analysis,
            "age_group_insights": age_group_insights,
            "community_insights": community_insights,
            "sna_concepts": sna_concepts,
            "source": "fallback",
        }

    # ------------------------------------------------------------------
    # Section extractor
    # ------------------------------------------------------------------

    def _extract_section(self, text: str, section: str) -> str:
        """
        Extract the content of a named section from the Gemini response.

        Looks for ``[SECTION]`` markers and returns the text until the
        next section marker or end-of-string.
        """
        # Pattern: [SECTION] ... until next [WORD] or end
        pattern = rf"\[{section}\](.*?)(?=\[[A-Z]+\]|$)"
        match = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        # Fallback: try **[SECTION]** style
        pattern2 = rf"\*\*\[{section}\]\*\*(.*?)(?=\*\*\[[A-Z]+\]\*\*|$)"
        match2 = re.search(pattern2, text, re.DOTALL | re.IGNORECASE)
        if match2:
            return match2.group(1).strip()
        return f"Section '{section}' not found in response."

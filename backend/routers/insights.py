"""
routers/insights.py — AI insights router for ViralScope API.

POST /insights calls GeminiService with the full simulation output
and returns structured narrative analysis.
"""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from services.gemini_service import GeminiService

router = APIRouter(tags=["Insights"])

_gemini = GeminiService()


# ------------------------------------------------------------------
# Request model
# ------------------------------------------------------------------

class InsightsRequest(BaseModel):
    model_config = {"extra": "ignore"}

    content: dict = Field(default_factory=dict, description="Content scenario dict")
    network_metrics: dict = Field(default_factory=dict, description="NetworkAnalyzer metrics dict")
    virality_result: dict = Field(default_factory=dict, description="ViralityScorer output dict")
    demographic_stats: Optional[dict] = Field(None, description="Per-age-group reach statistics")
    demographic_comparison: Optional[dict] = Field(None, description="Per-age-group reach statistics")
    simulation_summary: dict = Field(default_factory=dict, description="Multi-run simulation summary")


# ------------------------------------------------------------------
# Endpoint
# ------------------------------------------------------------------

@router.post("/insights")
def generate_insights(request: InsightsRequest) -> dict:
    """
    Generate AI-powered narrative insights for a completed simulation.

    Calls Google Gemini (gemini-1.5-flash) if an API key is configured;
    otherwise returns rich rule-based fallback insights.

    Returns sections: summary, propagation_analysis, age_group_insights,
    community_insights, sna_concepts, source.
    """
    stats = request.demographic_stats or request.demographic_comparison or {}
    payload = {
        "content": request.content,
        "network_metrics": request.network_metrics,
        "virality_result": request.virality_result,
        "demographic_stats": stats,
        "simulation_summary": request.simulation_summary,
    }

    insights = _gemini.generate_simulation_insights(payload)

    # Return with both top-level keys and nested keys for maximum frontend compatibility
    return {
        **insights,
        "summary": insights.get("summary", ""),
        "propagation": insights.get("propagation_analysis", ""),
        "propagation_analysis": insights.get("propagation_analysis", ""),
        "demographics": insights.get("age_group_insights", ""),
        "age_group_insights": insights.get("age_group_insights", ""),
        "communities": insights.get("community_insights", ""),
        "community_insights": insights.get("community_insights", ""),
        "sna_concepts": insights.get("sna_concepts", ""),
        "source": insights.get("source", "fallback"),
        "insights": insights,
        "gemini_available": _gemini.available,
    }


@router.get("/insights/status")
def insights_status() -> dict:
    """Return whether Gemini AI is available for insights generation."""
    return {
        "gemini_available": _gemini.available,
        "source": "gemini" if _gemini.available else "fallback",
        "message": (
            "Google Gemini is configured and available."
            if _gemini.available
            else "Gemini API key not set — using rule-based fallback insights."
        ),
    }

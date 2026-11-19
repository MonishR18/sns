"""
routers/analytics.py — Analytics and cross-cohort matrix endpoints for ViralScope API.

Provides:
  GET /api/analytics/category-age-matrix — Category × age performance matrix
  GET /api/analytics/transmission-matrix — Transmission matrix for a run
"""

from __future__ import annotations

import json
import os
from typing import Any, Optional

from fastapi import APIRouter, Query

from engines.demographic_engine import DemographicEngine
from engines.diffusion_engine import DiffusionEngine
from engines.network_analysis import NetworkAnalyzer
from engines.network_generator import NetworkGenerator

router = APIRouter(prefix="/analytics", tags=["Analytics"])

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
_CATALOG_PATH = os.path.join(_DATA_DIR, "content_catalog.json")
_PROFILES_PATH = os.path.join(_DATA_DIR, "simulation_profiles.json")

# In-memory cache for category-age matrix: key -> result
_MATRIX_CACHE: dict[str, dict] = {}


def _load_catalog() -> list[dict]:
    with open(_CATALOG_PATH, encoding="utf-8") as f:
        catalog = json.load(f)
    scenarios = []
    for category in catalog.get("categories", []):
        for scenario in category.get("scenarios", []):
            s = dict(scenario)
            s["category"] = category.get("label", "")
            s["category_id"] = category.get("id", "")
            scenarios.append(s)
    return scenarios


def _load_profiles() -> list[dict]:
    with open(_PROFILES_PATH, encoding="utf-8") as f:
        return json.load(f).get("profiles", [])


@router.get("/category-age-matrix")
def get_category_age_matrix(
    profile_id: str = Query("platform_neutral", description="Simulation profile ID"),
    n_nodes: int = Query(300, ge=100, le=1000, description="Nodes per test network"),
    seed: int = Query(42, description="Random seed"),
    demographic_mode: str = Query("india_weighted", description="'india_weighted' or 'balanced'"),
) -> dict:
    """
    Compute Category × Age Performance Matrix (Phase 7).

    Evaluates representative scenarios across all categories against
    the six demographic cohorts and returns the reach rate matrix.
    Cached in-memory.
    """
    cache_key = f"{profile_id}_{n_nodes}_{seed}_{demographic_mode}"
    if cache_key in _MATRIX_CACHE:
        return _MATRIX_CACHE[cache_key]

    profiles = _load_profiles()
    profile = next((p for p in profiles if p["id"] == profile_id), profiles[0])

    scenarios = _load_catalog()
    # Group scenarios by category
    categories_dict: dict[str, list[dict]] = {}
    for s in scenarios:
        cat_label = s.get("category", "General")
        categories_dict.setdefault(cat_label, []).append(s)

    demo_engine = DemographicEngine()
    generator = NetworkGenerator()
    diffusion = DiffusionEngine()
    analyzer = NetworkAnalyzer()

    # Pre-generate network once
    demo_data = demo_engine.generate_distribution(mode=demographic_mode, n_nodes=n_nodes, seed=seed)
    G = generator.generate(profile=profile, n_nodes=n_nodes, seed=seed, demographic_data=demo_data)
    node_data = {int(nid): dict(attrs) for nid, attrs in G.nodes(data=True)}
    metrics = analyzer.compute_metrics(G, seed=seed)
    pagerank = metrics.pop("pagerank", {})
    communities = metrics.get("communities", [])

    matrix: dict[str, dict[str, float]] = {}

    for cat_label, cat_scenarios in categories_dict.items():
        # Representative scenario: first scenario of category
        rep_scenario = cat_scenarios[0]
        res = diffusion.run_multiple_simulations(
            G=G,
            content=rep_scenario,
            profile=profile,
            node_data=node_data,
            n_runs=3,
            model="IC",
            seed=seed,
            n_seeds=5,
            communities=communities,
            pagerank=pagerank,
        )
        stats = demo_engine.compute_age_group_stats(
            propagation_history=res["best_run"].get("propagation_history", []),
            node_data=node_data,
            best_run=res["best_run"],
        )
        matrix[cat_label] = {
            ag: round(stats[ag]["reach_rate"] * 100, 1)
            for ag in demo_engine.AGE_GROUPS
        }

    result = {
        "profile_id": profile_id,
        "demographic_mode": demographic_mode,
        "age_groups": demo_engine.AGE_GROUPS,
        "matrix": matrix,
        "cached": False,
    }
    _MATRIX_CACHE[cache_key] = result
    return result

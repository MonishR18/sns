"""
routers/simulations.py — Full simulation pipeline router for ViralScope API.

POST /simulations/run orchestrates:
  1. Content & profile loading
  2. Demographic generation
  3. Network generation
  4. Network analysis
  5. Diffusion simulation (multiple runs)
  6. Virality scoring
  7. Demographic stats
  8. Node2Vec embeddings
"""

from __future__ import annotations

import json
import os
from typing import Any, Optional

import numpy as np
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from engines.demographic_engine import DemographicEngine
from engines.diffusion_engine import DiffusionEngine
from engines.network_analysis import NetworkAnalyzer
from engines.network_generator import NetworkGenerator
from engines.node2vec_module import Node2VecModule
from engines.virality_scorer import ViralityScorer

router = APIRouter(tags=["Simulations"])

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
_CATALOG_PATH = os.path.join(_DATA_DIR, "content_catalog.json")
_PROFILES_PATH = os.path.join(_DATA_DIR, "simulation_profiles.json")


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _numpy_safe(obj: Any) -> Any:
    """Recursively convert numpy types to native Python types."""
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, dict):
        return {k: _numpy_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_numpy_safe(v) for v in obj]
    return obj


def _load_json(path: str, label: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail=f"{label} file not found.")
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"{label} JSON error: {e}")


def _find_content(catalog: dict, content_id: str) -> dict:
    for category in catalog.get("categories", []):
        for scenario in category.get("scenarios", []):
            if scenario.get("id") == content_id:
                enriched = dict(scenario)
                enriched["category"] = category.get("label", "")
                enriched["category_id"] = category.get("id", "")
                return enriched
    raise HTTPException(
        status_code=404, detail=f"Content scenario '{content_id}' not found."
    )


def _find_profile(profiles_data: dict, profile_id: str) -> dict:
    for profile in profiles_data.get("profiles", []):
        if profile.get("id") == profile_id:
            return profile
    raise HTTPException(
        status_code=404, detail=f"Simulation profile '{profile_id}' not found."
    )


def _build_node_data(G) -> dict[int, dict]:
    """Extract node attribute dict from graph."""
    return {int(nid): dict(attrs) for nid, attrs in G.nodes(data=True)}


def _safe_propagation_history(history: list[dict]) -> list[dict]:
    """Return propagation history with capped node lists (max 500 per round)."""
    safe = []
    for record in history:
        safe.append({
            "round": int(record.get("round", 0)),
            "newly_activated": [int(n) for n in record.get("newly_activated", [])[:500]],
            "count": len(record.get("newly_activated", [])),
        })
    return safe


# ------------------------------------------------------------------
# Request model
# ------------------------------------------------------------------

class SimulationRunRequest(BaseModel):
    content_id: str = Field(..., description="Content scenario ID (e.g. 'ent_001')")
    profile_id: str = Field(..., description="Simulation profile ID (e.g. 'follower_centric')")
    n_nodes: int = Field(500, ge=50, le=5000, description="Number of network nodes")
    demographic_mode: str = Field(
        "india_weighted",
        description="'balanced' or 'india_weighted'",
    )
    diffusion_model: str = Field("IC", description="Diffusion model: 'IC' or 'LT'")
    n_seeds: int = Field(5, ge=1, le=50, description="Number of initial seed nodes")
    n_runs: int = Field(5, ge=1, le=20, description="Number of simulation trials")
    seed: int = Field(42, description="Master random seed")
    include_node2vec: bool = Field(True, description="Whether to compute Node2Vec embeddings")


# ------------------------------------------------------------------
# Main simulation endpoint
# ------------------------------------------------------------------

@router.post("/simulations/run")
def run_simulation(request: SimulationRunRequest) -> dict:  # noqa: C901
    """
    Run a full content virality simulation pipeline.

    Returns network data, metrics, propagation history, virality score,
    demographic breakdown, and Node2Vec embeddings.
    """
    # -- 1. Load data files ---------------------------------------------------
    catalog = _load_json(_CATALOG_PATH, "Content catalog")
    profiles_data = _load_json(_PROFILES_PATH, "Simulation profiles")

    content = _find_content(catalog, request.content_id)
    profile = _find_profile(profiles_data, request.profile_id)

    # -- 2. Demographic distribution ------------------------------------------
    demo_engine = DemographicEngine()
    demographic_data = demo_engine.generate_distribution(
        mode=request.demographic_mode,
        n_nodes=request.n_nodes,
        seed=request.seed,
    )

    # -- 3. Network generation -------------------------------------------------
    generator = NetworkGenerator()
    G = generator.generate(
        profile=profile,
        n_nodes=request.n_nodes,
        seed=request.seed,
        demographic_data=demographic_data,
    )
    graph_data = generator.get_graph_data(G)
    node_data = _build_node_data(G)

    # -- 4. Network analysis ---------------------------------------------------
    analyzer = NetworkAnalyzer()
    network_metrics = analyzer.compute_metrics(G)

    # PageRank for influential nodes
    try:
        from networkx.algorithms.link_analysis.pagerank_alg import _pagerank_python
        pagerank = _pagerank_python(G, alpha=0.85, max_iter=200)
    except Exception:
        pagerank = nx.pagerank(G, alpha=0.85, max_iter=200)
    top_influencers = analyzer.get_influential_nodes(G, pagerank, top_n=10)

    # -- 5. Diffusion simulation (multiple runs) --------------------------------
    diffusion = DiffusionEngine()
    multi_result = diffusion.run_multiple_simulations(
        G=G,
        content=content,
        profile=profile,
        node_data=node_data,
        n_runs=request.n_runs,
        model=request.diffusion_model,
        seed=request.seed,
    )

    best_run = multi_result["best_run"]

    # -- 6. Virality scoring ---------------------------------------------------
    scorer = ViralityScorer()
    virality_result = scorer.compute_virality_score(
        simulation_result=best_run,
        network_metrics=network_metrics,
        content=content,
        node_data=node_data,
    )

    # -- 7. Demographic stats --------------------------------------------------
    demographic_stats = demo_engine.compute_age_group_stats(
        propagation_history=best_run.get("propagation_history", []),
        node_data=node_data,
    )

    # -- 8. Node2Vec embeddings ------------------------------------------------
    node2vec_data: dict = {}
    if request.include_node2vec:
        try:
            n2v = Node2VecModule()
            n2v.fit(
                G,
                dimensions=32,          # lighter for API speed
                walk_length=15,
                num_walks=8,
                workers=1,
                seed=request.seed,
            )
            embeddings_2d = n2v.get_embeddings_2d()
            communities = network_metrics.get("communities", [])

            # Similar nodes for top 5 influencers
            similar_nodes: dict[int, list] = {}
            for inf in top_influencers[:5]:
                nid = inf["node_id"]
                similar_nodes[nid] = n2v.get_similar_nodes(nid, top_n=5)

            community_centroids = n2v.get_community_embeddings(communities[:20])  # top 20 comms

            node2vec_data = {
                "embeddings_2d": {str(k): v for k, v in embeddings_2d.items()},
                "similar_nodes": {str(k): v for k, v in similar_nodes.items()},
                "community_centroids": {str(k): v for k, v in community_centroids.items()},
            }
        except Exception as e:
            node2vec_data = {"error": str(e)}

    # -- 9. Build response -----------------------------------------------------
    # Prepare safe propagation history (best run)
    safe_history = _safe_propagation_history(best_run.get("propagation_history", []))

    # Build per-run summary (without large node lists)
    run_summaries = []
    for run in multi_result["all_runs"]:
        run_summaries.append({
            "run_index": run.get("run_index", 0),
            "total_activated": int(run.get("total_activated", 0)),
            "n_rounds": int(run.get("n_rounds", 0)),
            "seed_nodes": [int(n) for n in run.get("seed_nodes", [])],
        })

    # Network data: include all nodes, but cap edges at 5000 for large graphs
    edges = graph_data["edges"]
    if len(edges) > 5000:
        import random as _random
        _rng = _random.Random(request.seed)
        edges = _rng.sample(edges, 5000)

    response = {
        # Input echo
        "request": {
            "content_id": request.content_id,
            "profile_id": request.profile_id,
            "n_nodes": request.n_nodes,
            "demographic_mode": request.demographic_mode,
            "diffusion_model": request.diffusion_model,
            "n_seeds": request.n_seeds,
            "n_runs": request.n_runs,
            "seed": request.seed,
        },
        # Content & profile metadata
        "content": content,
        "profile": {
            "id": profile["id"],
            "label": profile["label"],
            "description": profile["description"],
            "graph_type": profile["graph_type"],
            "base_propagation_prob": profile["base_propagation_prob"],
        },
        # Network
        "network_data": {
            "nodes": graph_data["nodes"],
            "edges": edges,
        },
        # Analysis
        "network_metrics": {
            k: v for k, v in network_metrics.items()
            if k not in ("communities", "degree_distribution")
        } | {
            "n_communities": len(network_metrics.get("communities", [])),
            "degree_distribution": network_metrics.get("degree_distribution", [])[:50],
        },
        "top_influencers": top_influencers,
        # Simulation results
        "simulation_summary": {
            "model": request.diffusion_model,
            "n_runs": request.n_runs,
            "mean_activated": multi_result["mean_activated"],
            "std_activated": multi_result["std_activated"],
            "min_activated": multi_result["min_activated"],
            "max_activated": multi_result["max_activated"],
            "run_summaries": run_summaries,
        },
        # Best run details
        "propagation_history": safe_history,
        "best_run": {
            "run_index": best_run.get("run_index", 0),
            "total_activated": int(best_run.get("total_activated", 0)),
            "n_rounds": int(best_run.get("n_rounds", 0)),
            "seed_nodes": [int(n) for n in best_run.get("seed_nodes", [])],
            "activated_nodes": [int(n) for n in best_run.get("activated_nodes", [])[:2000]],
        },
        # Scoring
        "virality_result": virality_result,
        # Demographics
        "demographic_distribution": demographic_data,
        "demographic_comparison": demographic_stats,
        # Embeddings
        "node2vec_data": node2vec_data,
    }

    return _numpy_safe(response)

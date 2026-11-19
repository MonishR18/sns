"""
routers/simulations.py — Full simulation pipeline router for ViralScope API.

POST /simulations/run orchestrates:
  1. Content & profile loading
  2. Demographic generation
  3. Network generation
  4. Network analysis (PageRank computed once here)
  5. Diffusion simulation (multiple runs) with n_seeds from request (D2 fix)
  6. Virality scoring across all runs (D8 fix)
  7. Demographic stats
  8. Node2Vec embeddings
  9. Enrich all network nodes with per-simulation attributes (D4 fix)
  10. Node-induced subgraph sampling (D13 fix)

Phase fixes applied: D2, D3, D4, D8, D9, D13
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import random as _random
from typing import Any, Optional

import networkx as nx
import numpy as np
from fastapi import APIRouter, HTTPException
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from engines.demographic_engine import DemographicEngine
from engines.diffusion_engine import DiffusionEngine
from engines.network_analysis import NetworkAnalyzer
from engines.network_generator import NetworkGenerator
from engines.node2vec_module import Node2VecModule
from engines.virality_scorer import ViralityScorer
from engines.extensions import run_all_extensions
from routers.network import get_cached_network, _NETWORK_CACHE

router = APIRouter(tags=["Simulations"])

_RUNS_CACHE: dict[str, dict] = {}
_MAX_RUNS_CACHE = 50

_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
_CATALOG_PATH = os.path.join(_DATA_DIR, "content_catalog.json")
_PROFILES_PATH = os.path.join(_DATA_DIR, "simulation_profiles.json")

# Max nodes shown in the graph visualisation (D13 fix)
_VIZ_NODE_CAP = 1500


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


def _build_node_data(G: nx.Graph) -> dict[int, dict]:
    """Extract node attribute dict from graph."""
    return {int(nid): dict(attrs) for nid, attrs in G.nodes(data=True)}


def _safe_propagation_history(history: list[dict]) -> list[dict]:
    """Return propagation history with capped node lists (max 500 per round)."""
    safe = []
    for record in history:
        newly = record.get("newly_activated", [])
        safe.append({
            "round": int(record.get("round", 0)),
            "newly_activated": [int(n) for n in newly[:500]],
            "count": len(newly),
        })
    return safe


def _build_knowledge_graph(
    sampled_nodes: list[dict],
    sampled_edges: list[dict],
    content: dict,
    best_run: dict,
    communities_summary: list[dict],
    top_influencer_ids: set[int],
    node_data: dict[int, dict],
) -> dict:
    """
    Build heterogeneous knowledge graph per PRD section 10 / Phase 6.

    Node types: user, content, topic, community.
    Edge types: connected_to, shares, influences, belongs_to, related_to.
    """
    kg_nodes: list[dict] = []
    kg_edges: list[dict] = []
    sampled_user_ids = {n["id"] for n in sampled_nodes}

    # 1. User nodes
    for node in sampled_nodes:
        n_copy = dict(node)
        n_copy["type"] = "user"
        n_copy["id"] = str(node["id"])
        n_copy["label"] = f"User #{node['id']}"
        kg_nodes.append(n_copy)

    # 2. Content node (1 node)
    content_node_id = f"content_{content.get('id', 'default')}"
    kg_nodes.append({
        "id": content_node_id,
        "label": content.get("topic", "Content"),
        "type": "content",
        "category": content.get("category", ""),
        "appeal_factor": content.get("appeal_factor", 0.5),
        "format": content.get("format", ""),
    })

    # 3. Topic nodes (one per interest tag)
    interest_tags = content.get("interest_tags", [])
    for tag in interest_tags:
        topic_id = f"topic_{tag}"
        kg_nodes.append({
            "id": topic_id,
            "label": f"#{tag}",
            "type": "topic",
            "tag": tag,
        })
        # Edge: content -> topic (related_to)
        kg_edges.append({
            "id": f"rel_{content_node_id}_{topic_id}",
            "source": content_node_id,
            "target": topic_id,
            "type": "related_to",
            "weight": 1.0,
        })

    # 4. Community nodes (detected communities)
    for cs in communities_summary[:15]:  # top 15 communities
        comm_id = f"community_{cs['id']}"
        kg_nodes.append({
            "id": comm_id,
            "label": f"Community {cs['id']}",
            "type": "community",
            "community_id": cs["id"],
            "size": cs.get("size", 0),
            "reach_rate": cs.get("reach_rate", 0.0),
        })

    # 5. User-to-user edges: connected_to
    for idx, e in enumerate(sampled_edges):
        kg_edges.append({
            "id": f"conn_{idx}_{e['source']}_{e['target']}",
            "source": str(e["source"]),
            "target": str(e["target"]),
            "type": "connected_to",
            "weight": float(e.get("weight", 0.5)),
        })

    # 6. Activation edges: shares and influences (from displayed run)
    activated_by = best_run.get("activated_by", {})
    activation_round = best_run.get("activation_round", {})
    for child_id, parent_id in activated_by.items():
        if parent_id is not None and child_id in sampled_user_ids and parent_id in sampled_user_ids:
            is_inf = parent_id in top_influencer_ids
            edge_type = "influences" if is_inf else "shares"
            rnd = int(activation_round.get(child_id, 1))
            kg_edges.append({
                "id": f"share_{parent_id}_{child_id}",
                "source": str(parent_id),
                "target": str(child_id),
                "type": edge_type,
                "round": rnd,
                "weight": 1.0,
            })

    # Seeds also share content: seed -> content
    for seed_id in best_run.get("seed_nodes", []):
        if seed_id in sampled_user_ids:
            kg_edges.append({
                "id": f"seed_share_{seed_id}",
                "source": str(seed_id),
                "target": content_node_id,
                "type": "shares",
                "round": 0,
                "weight": 1.0,
            })

    # 7. User -> Community: belongs_to
    for node in sampled_nodes:
        comm_val = node.get("community", -1)
        if comm_val >= 0 and comm_val < len(communities_summary):
            kg_edges.append({
                "id": f"comm_edge_{node['id']}_{comm_val}",
                "source": str(node["id"]),
                "target": f"community_{comm_val}",
                "type": "belongs_to",
                "weight": 0.5,
            })

    return {"nodes": kg_nodes, "edges": kg_edges}


def _enrich_nodes(
    graph_data: dict,
    node_data: dict[int, dict],
    best_run: dict,
    pagerank: dict,
    communities: list[list[int]],
    all_runs: list[dict],
    top_influencer_ids: set[int],
) -> list[dict]:
    """
    Enrich every node with simulation attributes. (D4 fix)

    Added fields:
        activation_round, is_seed, activated, pagerank,
        community, activated_by, activation_frequency, top_influencer
    """
    # Build community membership map
    node_community: dict[int, int] = {}
    for cid, comm in enumerate(communities):
        for n in comm:
            node_community[n] = cid

    # Build activation frequency: fraction of runs in which node activated
    n_runs = len(all_runs)
    activation_counts: dict[int, int] = {}
    for run in all_runs:
        for nid in run.get("activated_nodes", []):
            activation_counts[nid] = activation_counts.get(nid, 0) + 1

    best_activation_round = best_run.get("activation_round", {})
    best_activated_by = best_run.get("activated_by", {})
    best_seed_set = set(best_run.get("seed_nodes", []))
    best_activated_set = set(best_run.get("activated_nodes", []))

    enriched: list[dict] = []
    for node in graph_data["nodes"]:
        nid = int(node["id"])
        entry = dict(node)
        entry["activation_round"] = int(best_activation_round.get(nid, -1))
        entry["is_seed"] = nid in best_seed_set
        entry["activated"] = nid in best_activated_set
        entry["pagerank"] = round(float(pagerank.get(nid, 0.0)), 6)
        entry["community"] = int(node_community.get(nid, -1))
        entry["activated_by"] = (
            int(best_activated_by[nid])
            if nid in best_activated_by and best_activated_by[nid] is not None
            else None
        )
        entry["activation_frequency"] = round(
            activation_counts.get(nid, 0) / max(n_runs, 1), 4
        )
        entry["top_influencer"] = nid in top_influencer_ids
        enriched.append(entry)
    return enriched


def _sample_induced_subgraph(
    G: nx.Graph,
    full_nodes: list[dict],
    full_edges: list[dict],
    best_run: dict,
    pagerank: dict,
    seed: int,
    cap: int = _VIZ_NODE_CAP,
) -> tuple[list[dict], list[dict], bool, dict]:
    """
    Sample a node-induced subgraph for display (D13 fix).

    Priority: seeds + all activated nodes (up to cap), then top-50 PageRank,
    then random fill from remaining nodes. Returns induced-subgraph edges.

    Returns (nodes, edges, sampled_flag, sampling_info)
    """
    total_nodes = len(full_nodes)
    if total_nodes <= cap:
        return full_nodes, full_edges, False, {
            "total_nodes": total_nodes,
            "shown_nodes": total_nodes,
        }

    rng = _random.Random(seed)
    seed_set = set(int(n) for n in best_run.get("seed_nodes", []))
    activated_set = set(int(n) for n in best_run.get("activated_nodes", []))

    # Priority pool: seeds + activated (capped)
    priority_ids: list[int] = list(seed_set | activated_set)
    if len(priority_ids) > cap:
        priority_ids = priority_ids[:cap]

    shown_ids: set[int] = set(priority_ids)

    # Top-50 PageRank nodes
    if len(shown_ids) < cap:
        pr_sorted = sorted(pagerank.items(), key=lambda x: x[1], reverse=True)
        for nid, _ in pr_sorted[:50]:
            if len(shown_ids) >= cap:
                break
            shown_ids.add(int(nid))

    # Random fill
    if len(shown_ids) < cap:
        all_ids = [n["id"] for n in full_nodes]
        remaining = [n for n in all_ids if n not in shown_ids]
        rng.shuffle(remaining)
        for nid in remaining:
            if len(shown_ids) >= cap:
                break
            shown_ids.add(int(nid))

    # Filter nodes
    sampled_nodes = [n for n in full_nodes if n["id"] in shown_ids]

    # Induced subgraph edges only
    sampled_edges = [
        e for e in full_edges
        if int(e["source"]) in shown_ids and int(e["target"]) in shown_ids
    ]

    return sampled_nodes, sampled_edges, True, {
        "total_nodes": total_nodes,
        "shown_nodes": len(sampled_nodes),
    }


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
    seed_strategy: str = Field(
        "affinity",
        description="Seed strategy: 'affinity' | 'pagerank' | 'random'",
    )
    n_runs: int = Field(5, ge=1, le=20, description="Number of simulation trials")
    seed: int = Field(42, description="Master random seed")
    include_node2vec: bool = Field(True, description="Whether to compute Node2Vec embeddings")
    include_extensions: bool = Field(True, description="Whether to compute advanced SNA syllabus extensions")
    graph_model_override: Optional[str] = Field(
        None,
        description="Graph model override: 'barabasi_albert' | 'watts_strogatz' | 'erdos_renyi' | 'community'",
    )
    base_prob_override: Optional[float] = Field(
        None, ge=0.001, le=0.95,
        description="Override auto-calibrated base propagation probability",
    )
    max_rounds: int = Field(20, ge=5, le=50, description="Maximum diffusion rounds")
    network_id: Optional[str] = Field(
        None,
        description="Optional network_id from prior /network/generate call to reuse network structure",
    )
    threshold_range: Optional[tuple[float, float]] = Field(
        None,
        description="Optional threshold range override for LT model (e.g. [0.2, 0.6])",
    )
    scoring_config: Optional[dict] = Field(
        None,
        description="Optional scoring weights and thresholds override",
    )


# ------------------------------------------------------------------
# Main simulation endpoint
# ------------------------------------------------------------------

@router.post("/simulations/run")
def run_simulation(request: SimulationRunRequest) -> dict:  # noqa: C901
    """
    Run a full content virality simulation pipeline.

    Returns network data, metrics, propagation history, virality score
    (mean across runs with std/min/max), demographic breakdown, and
    Node2Vec embeddings.
    """
    # -- 1. Load data files ---------------------------------------------------
    catalog = _load_json(_CATALOG_PATH, "Content catalog")
    profiles_data = _load_json(_PROFILES_PATH, "Simulation profiles")

    content = _find_content(catalog, request.content_id)
    profile = _find_profile(profiles_data, request.profile_id)

    # Check for cached network from /network/generate or identical params
    cached_net = None
    if request.network_id:
        cached_net = get_cached_network(request.network_id)
    if not cached_net:
        cache_key = f"{profile['id']}_{request.graph_model_override}_{request.n_nodes}_{request.demographic_mode}_{request.seed}"
        cached_net = get_cached_network(cache_key)

    demo_engine = DemographicEngine()

    if cached_net:
        G = cached_net["G"]
        demographic_data = cached_net["demographic_data"]
        graph_data = cached_net["graph_data"]
        node_data = cached_net["node_data"]
        network_metrics = dict(cached_net["metrics"])
        pagerank = cached_net["pagerank"]
        communities = network_metrics.get("communities", [])
        top_influencers = cached_net["top_influencers"]
        top_influencer_ids = {inf["node_id"] for inf in top_influencers}
    else:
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
            graph_model_override=request.graph_model_override,
        )
        graph_data = generator.get_graph_data(G)
        node_data = _build_node_data(G)

        # -- 4. Network analysis (PageRank computed ONCE here) ---------------------
        analyzer = NetworkAnalyzer()
        network_metrics = analyzer.compute_metrics(G, seed=request.seed)

        # Extract reusable pagerank dict
        pagerank = network_metrics.pop("pagerank", {})  # remove from metrics dict (sent separately)
        communities = network_metrics.get("communities", [])

        top_influencers = analyzer.get_influential_nodes(G, pagerank, top_n=10)
        top_influencer_ids = {inf["node_id"] for inf in top_influencers}

        # Cache for subsequent reuse
        cache_key = f"{profile['id']}_{request.graph_model_override}_{request.n_nodes}_{request.demographic_mode}_{request.seed}"
        cached_obj = {
            "G": G,
            "node_data": node_data,
            "graph_data": graph_data,
            "metrics": network_metrics,
            "pagerank": pagerank,
            "demographic_data": demographic_data,
            "profile": profile,
            "top_influencers": top_influencers,
        }
        _NETWORK_CACHE[cache_key] = cached_obj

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
        n_seeds=request.n_seeds,            # D2 fix: use from request
        seed_strategy=request.seed_strategy,
        base_prob_override=request.base_prob_override,
        max_rounds=request.max_rounds,
        communities=communities,
        pagerank=pagerank,
    )

    best_run = multi_result["best_run"]
    all_runs = multi_result["all_runs"]
    calibrated_base_prob = multi_result.get("calibrated_base_prob", profile.get("base_propagation_prob", 0.08))

    # -- 6. Virality scoring across all runs (D8 fix) --------------------------
    scorer = ViralityScorer()
    virality_result = scorer.compute_virality_across_runs(
        all_runs=all_runs,
        network_metrics=network_metrics,
        content=content,
        node_data=node_data,
    )

    # -- 7. Demographic stats & transmission matrix (Phase 7) -----------------
    prop_probs_for_stats = diffusion.compute_propagation_probs(
        G=G,
        content=content,
        node_data=node_data,
        base_prob=calibrated_base_prob,
        seed=request.seed,
        communities=communities,
        community_strength=float(profile.get("community_strength", 0.5)),
    )
    demographic_comparison = demo_engine.compute_age_group_stats(
        propagation_history=best_run.get("propagation_history", []),
        node_data=node_data,
        best_run=best_run,
        propagation_probs=prop_probs_for_stats,
    )
    transmission_matrix = demo_engine.compute_transmission_matrix(
        activated_by=best_run.get("activated_by", {}),
        node_data=node_data,
    )

    # Update communities_summary with real reach rates
    activated_set = set(best_run.get("activated_nodes", []))
    for cs in network_metrics.get("communities_summary", []):
        comm = communities[cs["id"]] if cs["id"] < len(communities) else []
        if comm:
            reached = len(set(comm) & activated_set)
            cs["reach_rate"] = round(reached / len(comm), 4)

    # -- 8. Node2Vec embeddings ------------------------------------------------
    node2vec_data: dict = {}
    if request.include_node2vec:
        try:
            n2v = Node2VecModule()
            # Scale params with graph size
            n = G.number_of_nodes()
            dims = 64 if n <= 1000 else 32
            walks = 10 if n <= 1000 else 6
            n2v.fit(
                G,
                dimensions=dims,
                walk_length=20 if n <= 1000 else 15,
                num_walks=walks,
                workers=1,
                seed=request.seed,
            )
            embeddings_2d = n2v.get_embeddings_2d()

            # Similar nodes for top 5 influencers
            similar_nodes: dict[int, list] = {}
            for inf in top_influencers[:5]:
                nid = inf["node_id"]
                similar_nodes[nid] = n2v.get_similar_nodes(nid, top_n=5)

            community_centroids = n2v.get_community_embeddings(communities[:20])
            role_analysis = n2v.compute_role_analysis(G, communities, n_clusters=4)

            node2vec_data = {
                "embeddings_2d": {str(k): v for k, v in embeddings_2d.items()},
                "similar_nodes": {str(k): v for k, v in similar_nodes.items()},
                "community_centroids": {str(k): v for k, v in community_centroids.items()},
                "role_analysis": role_analysis,
                "embedding_source": n2v.embedding_source,
                "embedding_params": {
                    "dimensions": dims,
                    "walk_length": 20 if n <= 1000 else 15,
                    "num_walks": walks,
                },
            }
        except Exception as e:
            node2vec_data = {"error": str(e), "embedding_source": "mock"}

    # -- 9. Enrich nodes with simulation attributes (D4 fix) ------------------
    enriched_nodes = _enrich_nodes(
        graph_data=graph_data,
        node_data=node_data,
        best_run=best_run,
        pagerank=pagerank,
        communities=communities,
        all_runs=all_runs,
        top_influencer_ids=top_influencer_ids,
    )
    graph_data["nodes"] = enriched_nodes

    # -- 10. Node-induced subgraph sampling (D13 fix) --------------------------
    sampled_nodes, sampled_edges, is_sampled, sampling_info = _sample_induced_subgraph(
        G=G,
        full_nodes=graph_data["nodes"],
        full_edges=graph_data["edges"],
        best_run=best_run,
        pagerank=pagerank,
        seed=request.seed,
        cap=_VIZ_NODE_CAP,
    )

    # -- 11. Build Knowledge Graph (Phase 6) -----------------------------------
    knowledge_graph = _build_knowledge_graph(
        sampled_nodes=sampled_nodes,
        sampled_edges=sampled_edges,
        content=content,
        best_run=best_run,
        communities_summary=network_metrics.get("communities_summary", []),
        top_influencer_ids=top_influencer_ids,
        node_data=node_data,
    )

    # -- 11b. Advanced SNA Syllabus Extensions (Phase 9) -----------------------
    extensions_data = None
    if request.include_extensions and request.n_nodes <= 1500:
        try:
            extensions_data = run_all_extensions(
                G=G,
                top_influencers=top_influencers,
                appeal_factor=content.get("appeal_factor", 0.5),
                seed=request.seed,
            )
        except Exception as e:
            extensions_data = {"error": str(e)}

    # -- 12. Build response ----------------------------------------------------
    safe_history = _safe_propagation_history(best_run.get("propagation_history", []))

    # Build per-run summary
    run_summaries = []
    for run in all_runs:
        run_summaries.append({
            "run_index": run.get("run_index", 0),
            "total_activated": int(run.get("total_activated", 0)),
            "n_rounds": int(run.get("n_rounds", 0)),
            "seed_nodes": [int(n) for n in run.get("seed_nodes", [])],
        })

    # Build activation edges (sharer → receiver in best run)
    activated_by = best_run.get("activated_by", {})
    activation_round_map = best_run.get("activation_round", {})
    activation_edges = []
    for node_id, parent in activated_by.items():
        if parent is not None:
            rnd = int(activation_round_map.get(node_id, -1))
            activation_edges.append({
                "source": int(parent),
                "target": int(node_id),
                "round": rnd,
                "type": "shares",
            })

    response = {
        # Input echo
        "request": {
            "content_id": request.content_id,
            "profile_id": request.profile_id,
            "n_nodes": request.n_nodes,
            "demographic_mode": request.demographic_mode,
            "diffusion_model": request.diffusion_model,
            "n_seeds": request.n_seeds,
            "seed_strategy": request.seed_strategy,
            "n_runs": request.n_runs,
            "seed": request.seed,
            "max_rounds": request.max_rounds,
        },
        # Content & profile metadata
        "content": content,
        "profile": {
            "id": profile["id"],
            "label": profile["label"],
            "description": profile["description"],
            "graph_type": profile["graph_type"],
            "base_propagation_prob": profile["base_propagation_prob"],
            "calibrated_base_prob": calibrated_base_prob,
            "target_r0": profile.get("target_r0", 1.0),
        },
        # Network (D13 fix: node-induced subgraph)
        "network_data": {
            "nodes": sampled_nodes,
            "edges": sampled_edges,
            "sampled": is_sampled,
            "sampling_info": sampling_info,
        },
        # Activation lineage edges
        "activation_edges": activation_edges[:5000],
        # Analysis — canonical keys (D3 fix)
        "network_metrics": {
            k: v for k, v in network_metrics.items()
            if k not in ("communities",)
        } | {
            "degree_distribution": network_metrics.get("degree_distribution", []),
            "communities_summary": network_metrics.get("communities_summary", []),
            "n_communities": network_metrics.get("n_communities", 0),
            "avg_clustering": network_metrics.get("avg_clustering", 0.0),
        },
        "top_influencers": top_influencers,  # uses node_id key (D3 fix)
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
        # Best run details (D3: canonical key names)
        "propagation_history": safe_history,
        "best_run": {
            "run_index": best_run.get("run_index", 0),
            "total_activated": int(best_run.get("total_activated", 0)),
            "n_rounds": int(best_run.get("n_rounds", 0)),
            "seed_nodes": [int(n) for n in best_run.get("seed_nodes", [])],
            "activated_nodes": [int(n) for n in best_run.get("activated_nodes", [])[:2000]],
        },
        # Scoring (D8 fix: across all runs)
        "virality_result": virality_result,
        "scoring_config": scorer.scoring_config,
        # Demographics (D3 fix: canonical key)
        "demographic_distribution": demographic_data,
        "demographic_comparison": demographic_comparison,
        "transmission_matrix": transmission_matrix,
        # Knowledge Graph (Phase 6)
        "knowledge_graph": knowledge_graph,
        # Syllabus Extensions (Phase 9)
        "extensions": extensions_data,
        # Embeddings
        "node2vec_data": node2vec_data,
        # Compact summary for Gemini insights (D11 partial fix)
        "summary_for_insights": {
            "content": {
                "id": content.get("id"),
                "topic": content.get("topic"),
                "category": content.get("category"),
                "appeal_factor": content.get("appeal_factor"),
            },
            "profile": {
                "id": profile["id"],
                "label": profile["label"],
                "graph_type": profile["graph_type"],
            },
            "network_metrics": {
                "n_nodes": network_metrics.get("n_nodes"),
                "n_edges": network_metrics.get("n_edges"),
                "avg_degree": network_metrics.get("avg_degree"),
                "modularity": network_metrics.get("modularity"),
                "n_communities": network_metrics.get("n_communities"),
                "avg_clustering": network_metrics.get("avg_clustering"),
            },
            "virality_result": {
                "score": virality_result.get("score"),
                "score_std": virality_result.get("score_std"),
                "classification": virality_result.get("classification"),
                "components": virality_result.get("components"),
            },
            "simulation_summary": {
                "model": request.diffusion_model,
                "n_runs": request.n_runs,
                "mean_activated": multi_result["mean_activated"],
                "std_activated": multi_result["std_activated"],
            },
            "demographic_comparison": {
                ag: {
                    "reach_rate": stats["reach_rate"],
                    "total": stats["total"],
                }
                for ag, stats in demographic_comparison.items()
            },
            "top_influencers": [
                {"node_id": inf["node_id"], "pagerank": inf["pagerank"]}
                for inf in top_influencers[:5]
            ],
        },
    }

    # Generate deterministic run_id & cache run
    run_cache_key = f"{request.content_id}_{request.profile_id}_{request.seed}_{request.n_runs}_{request.n_seeds}_{request.diffusion_model}_{request.n_nodes}"
    run_id = f"run_{hashlib.md5(run_cache_key.encode()).hexdigest()[:12]}"
    response["run_id"] = run_id

    safe_response = _numpy_safe(response)

    if len(_RUNS_CACHE) >= _MAX_RUNS_CACHE:
        oldest_k = next(iter(_RUNS_CACHE))
        del _RUNS_CACHE[oldest_k]
    _RUNS_CACHE[run_id] = safe_response

    return safe_response


@router.get("/runs/{run_id}/export")
def export_simulation_run(run_id: str, format: str = "json") -> Any:
    """Export simulation results as JSON or CSV file per PRD data section."""
    run = _RUNS_CACHE.get(run_id)
    if not run:
        raise HTTPException(
            status_code=404,
            detail=f"Simulation run '{run_id}' not found in active session cache.",
        )

    if format.lower() == "csv":
        nodes = run.get("network_data", {}).get("nodes", [])
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "node_id", "age_group", "activity_level", "influence_score",
            "pagerank", "community", "is_seed", "activated",
            "activation_round", "activated_by", "activation_frequency"
        ])
        for n in nodes:
            writer.writerow([
                n.get("id"),
                n.get("age_group"),
                n.get("activity_level"),
                n.get("influence_score"),
                n.get("pagerank"),
                n.get("community"),
                n.get("is_seed"),
                n.get("activated"),
                n.get("activation_round"),
                n.get("activated_by"),
                n.get("activation_frequency"),
            ])
        csv_data = output.getvalue()
        return Response(
            content=csv_data,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=viralscope_{run_id}.csv"},
        )

    return JSONResponse(
        content=run,
        headers={"Content-Disposition": f"attachment; filename=viralscope_{run_id}.json"},
    )

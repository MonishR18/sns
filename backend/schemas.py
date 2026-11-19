"""
schemas.py — Pydantic response and request models for ViralScope API.

Defines the canonical response contracts for /simulations/run and /network/generate.
"""

from __future__ import annotations

from typing import Any, List, Literal, Optional
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Common / Sub-models
# ---------------------------------------------------------------------------

class SamplingInfo(BaseModel):
    total_nodes: int = Field(..., description="Total nodes in the simulated network")
    shown_nodes: int = Field(..., description="Nodes included in the visualised subgraph")


class NetworkNode(BaseModel):
    id: int
    age_group: str = Field("25-34", description="Demographic age cohort")
    interests: List[str] = Field(default_factory=list, description="Assigned interest tags")
    activity_level: float = Field(..., description="Sharing activity level 0.1-1.0")
    influence_score: float = Field(..., description="Structural influence score 0.0-1.0")
    pagerank: float = Field(0.0, description="PageRank centrality score")
    community: int = Field(-1, description="Detected community ID")
    is_seed: bool = Field(False, description="Whether node was an initial cascade seed")
    activated: bool = Field(False, description="Whether node was reached in the displayed run")
    activation_round: int = Field(-1, description="Round activated (-1 if never)")
    activated_by: Optional[int] = Field(None, description="Parent node ID that activated this node")
    activation_frequency: float = Field(0.0, description="Fraction of simulation trials node activated")
    top_influencer: bool = Field(False, description="Whether node is among top-10 influencers")


class NetworkEdge(BaseModel):
    source: int
    target: int
    weight: float = Field(1.0, description="Tie strength / interaction weight")
    type: str = Field("connected_to", description="Edge type: connected_to | shares | influences | belongs_to | related_to")
    round: Optional[int] = Field(None, description="Round when sharing occurred")


class NetworkData(BaseModel):
    nodes: List[NetworkNode]
    edges: List[NetworkEdge]
    sampled: bool = Field(False, description="True if visual graph is an induced subgraph sample")
    sampling_info: SamplingInfo


class DegreeEntry(BaseModel):
    degree: int
    count: int


class CommunitySummary(BaseModel):
    id: int
    size: int
    reach_rate: float = Field(0.0, description="Fraction of community members reached in displayed run")


class TopInfluencer(BaseModel):
    node_id: int
    pagerank: float
    degree: int
    in_degree: Optional[int] = 0
    out_degree: Optional[int] = 0
    age_group: str
    influence_score: float
    activity_level: float
    interests: List[str] = Field(default_factory=list)


class NetworkMetrics(BaseModel):
    n_nodes: int
    n_edges: int
    avg_degree: float
    density: float
    avg_clustering: float
    transitivity: float
    n_communities: int
    communities_summary: List[CommunitySummary] = Field(default_factory=list)
    degree_distribution: List[DegreeEntry] = Field(default_factory=list)
    top_pagerank: List[dict] = Field(default_factory=list)
    modularity: Optional[float] = 0.0
    diameter: Optional[int] = 0
    avg_path_length: Optional[float] = 0.0
    reciprocity: Optional[float] = None


class RunSummary(BaseModel):
    run_index: int
    total_activated: int
    n_rounds: int
    seed_nodes: List[int]


class SimulationSummary(BaseModel):
    model: str = Field(..., description="Diffusion model: 'IC' or 'LT'")
    n_runs: int = Field(..., description="Number of simulation trials")
    mean_activated: float
    std_activated: float
    min_activated: int
    max_activated: int
    run_summaries: List[RunSummary] = Field(default_factory=list)


class PropagationRound(BaseModel):
    round: int
    count: int
    newly_activated: List[int] = Field(default_factory=list)


class BestRun(BaseModel):
    run_index: int
    total_activated: int
    n_rounds: int
    seed_nodes: List[int]
    activated_nodes: List[int] = Field(default_factory=list)


class ViralityComponents(BaseModel):
    reach: float = Field(..., description="Normalised reach 0.0-1.0 (weight 0.45)")
    velocity: float = Field(..., description="Propagation velocity 0.0-1.0 (weight 0.20)")
    community_coverage: float = Field(..., description="Community penetration 0.0-1.0 (weight 0.20)")
    cascade_depth: float = Field(..., description="Cascade depth 0.0-1.0 (weight 0.15)")


class ViralityResult(BaseModel):
    score: float = Field(..., ge=0.0, le=100.0, description="Mean Virality Index across runs (0-100)")
    score_std: Optional[float] = Field(0.0, description="Standard deviation of VI across runs")
    score_min: Optional[float] = Field(None, description="Minimum VI across runs")
    score_max: Optional[float] = Field(None, description="Maximum VI across runs")
    per_run_scores: Optional[List[float]] = Field(default_factory=list)
    classification: str = Field(..., description="'Low' | 'Medium' | 'High' | 'Very High'")
    components: ViralityComponents
    explanation: str
    scoring_config_note: Optional[str] = None


class DemographicCohortStats(BaseModel):
    reached: int = 0
    total: int = 0
    reach_rate: float = 0.0
    avg_activation_round: float = 0.0
    mean_p_incoming: Optional[float] = None
    cascade_participation: Optional[float] = None


class RequestEcho(BaseModel):
    content_id: str
    profile_id: str
    n_nodes: int
    demographic_mode: str
    diffusion_model: str
    n_seeds: int
    seed_strategy: Optional[str] = "affinity"
    n_runs: int
    seed: int
    max_rounds: Optional[int] = 20
    graph_model_override: Optional[str] = None


class ProfileEcho(BaseModel):
    id: str
    label: str
    description: str
    graph_type: str
    base_propagation_prob: float
    calibrated_base_prob: Optional[float] = None
    target_r0: Optional[float] = None
    reciprocity: Optional[float] = None


# ---------------------------------------------------------------------------
# Canonical Simulation Response Schema (Phase 2.1)
# ---------------------------------------------------------------------------

class SimulationRunResponse(BaseModel):
    run_id: Optional[str] = Field(None, description="Unique identifier for cached simulation run")
    request: RequestEcho
    content: dict
    profile: ProfileEcho
    network_data: NetworkData
    activation_edges: List[dict] = Field(default_factory=list)
    network_metrics: NetworkMetrics
    top_influencers: List[TopInfluencer]
    simulation_summary: SimulationSummary
    propagation_history: List[PropagationRound]
    best_run: BestRun
    virality_result: ViralityResult
    scoring_config: dict
    demographic_distribution: dict
    demographic_comparison: dict[str, DemographicCohortStats]
    node2vec_data: dict = Field(default_factory=dict)
    knowledge_graph: Optional[dict] = None
    extensions: Optional[dict] = None
    summary_for_insights: Optional[dict] = None


# ---------------------------------------------------------------------------
# Canonical Network Generate Response Schema
# ---------------------------------------------------------------------------

class NetworkGenerateResponse(BaseModel):
    network_id: str
    network_data: NetworkData
    network_metrics: NetworkMetrics
    top_influencers: List[TopInfluencer]
    demographic_distribution: dict

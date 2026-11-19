"""
routers/syllabus.py — SNA Syllabus reference router for ViralScope API.

Provides structured mapping of academic Social Network Analysis syllabus
concepts directly to their implementation functions, status, and response locations.
"""

from __future__ import annotations

from typing import Any, List
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["Syllabus"])


class SyllabusConcept(BaseModel):
    id: str
    unit: int
    unit_title: str
    name: str
    explanation: str
    implemented_in: str
    why_used: str
    status: str  # "Implemented" | "Extension"
    live_value_key: str


SYLLABUS_DATA: List[dict] = [
    # Unit 1
    {
        "id": "u1_graph_rep",
        "unit": 1,
        "unit_title": "Graph Theory & Representation",
        "name": "Graph Objects & Representation (nx.DiGraph)",
        "explanation": "A directed graph G=(V,E) where directed edges u->v denote that v can receive content shares from u. Stored as adjacency lists with edge attributes.",
        "implemented_in": "backend/engines/network_generator.py::NetworkGenerator.generate",
        "why_used": "Accurately represents asymmetric social relationships (e.g. followers) where information cascades follow edge directions.",
        "status": "Implemented",
        "live_value_key": "network_metrics.n_nodes",
    },
    {
        "id": "u1_heterogeneous_kg",
        "unit": 1,
        "unit_title": "Graph Theory & Representation",
        "name": "Heterogeneous Knowledge Graph",
        "explanation": "Multi-relational graph with 4 node classes (user, content, topic, community) and 5 edge classes (connected_to, shares, influences, belongs_to, related_to).",
        "implemented_in": "backend/routers/simulations.py::_build_knowledge_graph",
        "why_used": "Links social actors with the content they produce, the topics they discuss, and the communities they inhabit.",
        "status": "Implemented",
        "live_value_key": "knowledge_graph.nodes.length",
    },
    {
        "id": "u1_adjacency_density",
        "unit": 1,
        "unit_title": "Graph Theory & Representation",
        "name": "Graph Density & Sparsity",
        "explanation": "Network density measures the ratio of actual edges to possible edges: |E| / (|V|(|V|-1)) for directed graphs.",
        "implemented_in": "backend/engines/network_analysis.py::NetworkAnalyzer.compute_metrics",
        "why_used": "Real social graphs are sparse (density << 0.05). Tracking density ensures realistic connection limits.",
        "status": "Implemented",
        "live_value_key": "network_metrics.density",
    },
    # Unit 2
    {
        "id": "u2_power_law",
        "unit": 2,
        "unit_title": "Network Models & Degree Distribution",
        "name": "Power Law & Scale-Free Degree Distribution",
        "explanation": "Heavy-tailed degree distribution P(k) ~ k^(-alpha). Estimated using continuous Clauset-Shalizi-Newman MLE.",
        "implemented_in": "backend/engines/extensions.py::compute_power_law_fit",
        "why_used": "Determines whether the network contains super-spreader hubs that dominate information flow.",
        "status": "Implemented",
        "live_value_key": "extensions.power_law.alpha",
    },
    {
        "id": "u2_clustering",
        "unit": 2,
        "unit_title": "Network Models & Degree Distribution",
        "name": "Clustering Coefficient & Transitivity",
        "explanation": "Average local clustering C_avg measures the fraction of pairs of neighbors of a node that are connected, indicating triadic closure.",
        "implemented_in": "backend/engines/network_analysis.py::NetworkAnalyzer.compute_metrics",
        "why_used": "High clustering promotes social reinforcement and rapid intra-community message adoption.",
        "status": "Implemented",
        "live_value_key": "network_metrics.avg_clustering",
    },
    {
        "id": "u2_ba_model",
        "unit": 2,
        "unit_title": "Network Models & Degree Distribution",
        "name": "Barabási–Albert Preferential Attachment",
        "explanation": "Generates scale-free topologies where incoming nodes connect to existing nodes with probability proportional to degree.",
        "implemented_in": "backend/engines/network_generator.py::NetworkGenerator._generate_barabasi_albert",
        "why_used": "Produces the realistic heavy-tailed degree distributions characteristic of modern social platforms.",
        "status": "Implemented",
        "live_value_key": "network_metrics.avg_degree",
    },
    {
        "id": "u2_ws_model",
        "unit": 2,
        "unit_title": "Network Models & Degree Distribution",
        "name": "Watts–Strogatz Small-World Model",
        "explanation": "Starts from a 1D ring lattice and rewires edges with probability beta, creating high clustering alongside short average path lengths.",
        "implemented_in": "backend/engines/network_generator.py::NetworkGenerator._generate_watts_strogatz",
        "why_used": "Models platforms with tight-knit friendship circles and long-range bridges.",
        "status": "Implemented",
        "live_value_key": "network_metrics.avg_clustering",
    },
    # Unit 3
    {
        "id": "u3_pagerank",
        "unit": 3,
        "unit_title": "Centrality, Ranking & Community Detection",
        "name": "PageRank Centrality",
        "explanation": "Iterative random-walk stationary distribution with damping d=0.85, weighting in-links by the importance of their sources.",
        "implemented_in": "backend/engines/network_analysis.py::NetworkAnalyzer.compute_pagerank",
        "why_used": "Identifies high-prestige key influencers used for targeted seeding campaigns.",
        "status": "Implemented",
        "live_value_key": "top_influencers[0].pagerank",
    },
    {
        "id": "u3_hits",
        "unit": 3,
        "unit_title": "Centrality, Ranking & Community Detection",
        "name": "HITS Algorithm (Authorities & Hubs)",
        "explanation": "Mutual reinforcement algorithm separating content creators/authorities from content disseminators/hubs.",
        "implemented_in": "backend/engines/extensions.py::compute_hits",
        "why_used": "Complements PageRank by separating broadcasters from authorities and measuring their correlation.",
        "status": "Extension",
        "live_value_key": "extensions.hits.pagerank_authority_correlation",
    },
    {
        "id": "u3_louvain",
        "unit": 3,
        "unit_title": "Centrality, Ranking & Community Detection",
        "name": "Louvain Community Detection",
        "explanation": "Greedy modularity maximization operating in O(N log N) time, partitioning the network into cohesive clusters.",
        "implemented_in": "backend/engines/extensions.py::compute_louvain_communities",
        "why_used": "Detects structural sub-communities that constrain cross-boundary diffusion.",
        "status": "Implemented",
        "live_value_key": "extensions.louvain.louvain_modularity",
    },
    {
        "id": "u3_girvan_newman",
        "unit": 3,
        "unit_title": "Centrality, Ranking & Community Detection",
        "name": "Girvan–Newman Hierarchical Partitioning",
        "explanation": "Divisive algorithm iteratively removing edges with highest edge-betweenness centrality.",
        "implemented_in": "backend/engines/extensions.py::compute_girvan_newman",
        "why_used": "Benchmark divisive method tested on induced subgraph; compared against Louvain via NMI.",
        "status": "Extension",
        "live_value_key": "extensions.girvan_newman.nmi_with_louvain",
    },
    # Unit 4
    {
        "id": "u4_ic_model",
        "unit": 4,
        "unit_title": "Diffusion Models & Cascade Analysis",
        "name": "Independent Cascade (IC) Model",
        "explanation": "Probabilistic spreading where each active node attempts to infect inactive downstream neighbors with calibrated probability p_uv.",
        "implemented_in": "backend/engines/diffusion_engine.py::DiffusionEngine.run_independent_cascade",
        "why_used": "Primary simulation engine modeling viral word-of-mouth diffusion over directed social graphs.",
        "status": "Implemented",
        "live_value_key": "simulation_summary.mean_activated",
    },
    {
        "id": "u4_lt_model",
        "unit": 4,
        "unit_title": "Diffusion Models & Cascade Analysis",
        "name": "Linear Threshold (LT) Model",
        "explanation": "Threshold-based adoption where a node activates when the sum of normalized incoming weights exceeds threshold theta_v.",
        "implemented_in": "backend/engines/diffusion_engine.py::DiffusionEngine.run_linear_threshold",
        "why_used": "Simulates social conformity and bandwagon effects with strictly normalized incoming weights.",
        "status": "Implemented",
        "live_value_key": "virality_result.score",
    },
    {
        "id": "u4_robustness",
        "unit": 4,
        "unit_title": "Diffusion Models & Cascade Analysis",
        "name": "Network Robustness & Targeted Hub Attacks",
        "explanation": "Evaluates giant component preservation and cascade reach degradation after removing 5%, 10%, 20% of hubs vs random nodes.",
        "implemented_in": "backend/engines/extensions.py::compute_robustness_analysis",
        "why_used": "Assesses platform vulnerability to influencer churn and models counter-misinformation de-platforming strategies.",
        "status": "Extension",
        "live_value_key": "extensions.robustness.results[1].remaining_giant_ratio",
    },
    # Unit 5
    {
        "id": "u5_node2vec",
        "unit": 5,
        "unit_title": "Graph Embeddings & Representation Learning",
        "name": "Node2Vec Biased Random Walks",
        "explanation": "Second-order random walks parameterized by return p and in-out q, learning latent 64-dim embeddings via Skip-gram.",
        "implemented_in": "backend/engines/node2vec_module.py::Node2VecModule.fit",
        "why_used": "Captures structural similarity and latent community groupings without manual feature engineering.",
        "status": "Implemented",
        "live_value_key": "node2vec_data.role_analysis.nmi_vs_communities",
    },
    {
        "id": "u5_link_prediction",
        "unit": 5,
        "unit_title": "Graph Embeddings & Representation Learning",
        "name": "Link Prediction & Held-Out AUC",
        "explanation": "Topological similarity scoring using Jaccard coefficient and Adamic-Adar index; validated against 10% held-out test edges.",
        "implemented_in": "backend/engines/extensions.py::compute_link_prediction",
        "why_used": "Predicts potential future connections and validates topological structure predictability.",
        "status": "Extension",
        "live_value_key": "extensions.link_prediction.held_out_auc",
    },
    {
        "id": "u5_role_analysis",
        "unit": 5,
        "unit_title": "Graph Embeddings & Representation Learning",
        "name": "Structural Role Analysis (K-Means on Embeddings)",
        "explanation": "Clusters latent embedding vectors into functional structural archetypes: hubs, bridges, and periphery nodes.",
        "implemented_in": "backend/engines/node2vec_module.py::Node2VecModule.compute_role_analysis",
        "why_used": "Automatically categorizes user behavioral roles in spreading dynamics.",
        "status": "Implemented",
        "live_value_key": "node2vec_data.role_analysis.nmi_vs_communities",
    },
]


@router.get("/syllabus")
def get_syllabus() -> dict:
    """Return all SNA syllabus concepts mapped to their implementations and live status."""
    return {"concepts": SYLLABUS_DATA}

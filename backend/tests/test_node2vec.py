"""Test Node2Vec genuine embeddings, SBM separation, and role analysis.

API facts (verified):
  Node2VecModule() — constructor takes NO args
  .fit(G, dimensions=N, walk_length=N, num_walks=N, p=float, q=float, seed=N) -> None
  .embeddings -> dict[node, ndarray]  (after fit)
  .embedding_source -> str  (after fit)
  .compute_role_analysis(G, communities: list[list[int]], n_clusters=N)
     returns: {"nmi", "ari", "cluster_roles", "node_roles", "cluster_summaries"}
     "node_roles" is a dict[node, int] of length == len(G.nodes())
"""

import networkx as nx
import networkx.algorithms.community as nx_comm
import numpy as np
from engines.node2vec_module import Node2VecModule


def test_node2vec_sbm_community_separation():
    """Node2Vec embeddings must exhibit greater intra-block similarity than inter-block on SBM."""
    sizes = [25, 25, 25, 25]
    probs = [
        [0.35, 0.01, 0.01, 0.01],
        [0.01, 0.35, 0.01, 0.01],
        [0.01, 0.01, 0.35, 0.01],
        [0.01, 0.01, 0.01, 0.35],
    ]
    G = nx.stochastic_block_model(sizes, probs, seed=42, directed=True)

    # Node2VecModule() takes no constructor args — configure via .fit()
    n2v = Node2VecModule()
    n2v.fit(G, dimensions=32, walk_length=15, num_walks=10, p=1.0, q=0.5, seed=42)

    assert n2v.embedding_source == "node2vec"
    emb = n2v.embeddings
    assert emb is not None

    def cos_sim(u, v):
        vec_u = emb[u]
        vec_v = emb[v]
        norm = np.linalg.norm(vec_u) * np.linalg.norm(vec_v)
        return float(np.dot(vec_u, vec_v) / norm) if norm > 1e-9 else 0.0

    # Intra-block pairs (within block 0)
    intra_sims = [cos_sim(i, j) for i in range(10) for j in range(i + 1, 10)]
    # Inter-block pairs (block 0 vs block 1)
    inter_sims = [cos_sim(i, j) for i in range(10) for j in range(25, 35)]

    mean_intra = np.mean(intra_sims)
    mean_inter = np.mean(inter_sims)
    assert mean_intra > mean_inter, f"Expected intra {mean_intra:.3f} > inter {mean_inter:.3f}"


def test_role_analysis_clustering():
    """Role analysis k-means clustering must identify structural roles with NMI/ARI metrics."""
    G = nx.barabasi_albert_graph(80, 2, seed=42).to_directed()

    # Node2VecModule() takes no constructor args — configure via .fit()
    n2v = Node2VecModule()
    n2v.fit(G, dimensions=16, walk_length=10, num_walks=5, seed=42)

    # compute_role_analysis requires communities: list[list[int]]
    communities = [
        list(c)
        for c in nx_comm.greedy_modularity_communities(G.to_undirected())
    ]

    role_data = n2v.compute_role_analysis(G, communities=communities, n_clusters=3)

    # Verified output keys: nmi, ari, cluster_roles, node_roles, cluster_summaries
    assert "nmi" in role_data
    assert "ari" in role_data
    assert "node_roles" in role_data
    # node_roles maps every node to a cluster label
    assert len(role_data["node_roles"]) == 80
